// Native integration: separate DSOs, shared voice bus, actual VST entry points.
#include "mpc_vst2_abi.h"
#include "../common/VoiceBus.h"
#include "../plugins/TalkForge/src/Parameters.h"
#include <dlfcn.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cassert>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <thread>
#include <vector>
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
struct Plugin {
    void* lib=nullptr;AEffect* e=nullptr;
    explicit Plugin(const char* path) {
        lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);if(!lib){std::cerr<<dlerror()<<'\n';std::abort();}
        auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));assert(entry);e=entry(host);assert(e);
        call(effOpen);call(effSetSampleRate,0,0,nullptr,44100);call(effSetBlockSize,0,512);call(effMainsChanged,0,1);
    }
    ~Plugin(){call(effMainsChanged,0,0);call(effClose);dlclose(lib);}
    VstIntPtr call(int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,op,index,value,ptr,opt);}
    void set(int index,float v){e->setParameter(e,index,v);}
    float get(int index){return e->getParameter(e,index);}
    void process(float* l,float* r,int n){float* io[]={l,r};e->processReplacing(e,io,io,n);}
    std::vector<unsigned char> state(){void* p=nullptr;auto n=call(effGetChunk,0,0,&p);return {static_cast<unsigned char*>(p),static_cast<unsigned char*>(p)+n};}
};
static bool allZero(const float* data,int n){for(int i=0;i<n;++i)if(data[i]!=0)return false;return true;}
static void busUnitTests(){
    std::array<float,512> in{},out{};std::fill(in.begin(),in.end(),.25f);
    talkforge::VoiceBus sender,other,receiver,receiver2;
    assert(sender.available());receiver.selectReceiver(7);receiver2.selectReceiver(7);
    assert(sender.selectSender(7));assert(!other.selectSender(7));assert(sender.hasReceiver());
    assert(receiver.receive(out.data(),512,44100)==0);
    assert(sender.publish(in.data(),512,44100));
    assert(receiver.receive(out.data(),32,44100)==0); // subscribe without replaying history
    assert(receiver2.receive(out.data(),512,44100)==0);
    assert(sender.publish(in.data(),512,44100));
    assert(receiver.receive(out.data(),32,44100)==32);assert(out[0]==.25f);
    assert(receiver2.receive(out.data(),512,44100)==512);assert(out[511]==.25f);
    assert(receiver2.receive(out.data(),512,44100)==0);assert(allZero(out.data(),512));
    assert(receiver.receive(out.data(),32,48000)==0);
    sender.releaseSender();assert(other.selectSender(7));
    assert(receiver2.receive(out.data(),512,44100)==0); // previous owner's samples may not leak
    assert(other.publish(in.data(),512,44100));assert(receiver2.receive(out.data(),512,44100)==0);
    assert(other.publish(in.data(),512,44100));assert(receiver2.receive(out.data(),512,44100)==512);
    // Concurrent writer / readers repeatedly lap the finite ring. Each emitted
    // sample must be a complete atomic value, never torn or uninitialised.
    std::atomic<bool> done{false};
    std::thread writer([&]{for(int i=0;i<2000;++i)assert(other.publish(in.data(),512,44100));done.store(true);});
    while(!done.load()) { receiver2.receive(out.data(),512,44100);for(float v:out)assert(v==0.f||v==.25f); }
    writer.join();
}
int main(int argc,char** argv){
    assert(argc==3);busUnitTests();
    Plugin send(argv[1]),main(argv[2]);
    main.set(controls::voice_source,1);main.set(controls::synth_source,1);
    assert(send.e->uniqueID!=main.e->uniqueID);assert(main.e->numPrograms==6);
    std::array<float,512> vl{},vr{},il{},ir{};
    // Main-only receive defaults to silence rather than leaking a dry instrument.
    std::fill(il.begin(),il.end(),.2f);std::fill(ir.begin(),ir.end(),.2f);main.process(il.data(),ir.data(),512);assert(allZero(il.data(),512));
    // Send uses parameter 0 as a harmless smoothed gain. Track Mute is index 2.
    for(int block=0;block<100;++block){
        for(int i=0;i<512;++i){vl[i]=vr[i]=.35f*std::sin(float(i+block*512)*.07f);il[i]=ir[i]=.2f*std::sin(float(i+block*512)*.09f);}
        send.process(vl.data(),vr.data(),512);assert(allZero(vl.data(),512));
        main.process(il.data(),ir.data(),512);
    }
    assert(std::any_of(il.begin(),il.end(),[](float v){return std::fabs(v)>1e-6f;}));assert(main.get(22)>0); // Input Peak telemetry is driven by actual voice
    auto saved=main.state();main.set(1,.1f);main.call(effSetChunk,0,saved.size(),saved.data());assert(std::fabs(main.get(1)-54.f/84.f)<.0001f);
    // Telemetry is truly read-only, and not saved as project automation/state.
    int meter=22;assert(main.call(effVendorSpecific,0x4D506373,4,&meter)==1);
    const float previous=main.get(meter);main.set(meter,1);assert(main.get(meter)==previous);
    auto s1=main.state();main.process(il.data(),ir.data(),512);auto s2=main.state();assert(s1==s2);
    // Different bus -> no vocal; recovery after selecting the same bus.
    main.set(4,1.f);std::fill(il.begin(),il.end(),.2f);std::fill(ir.begin(),ir.end(),.2f);main.process(il.data(),ir.data(),32);assert(allZero(il.data(),32));
    main.set(4,0);
    // All six modes selectable and persistent; legacy mode index retained for 0.1 state compatibility.
    for(int mode=0;mode<6;++mode){main.set(3,float(mode)/5.f);auto chunk=main.state();main.set(3,0);main.call(effSetChunk,0,chunk.size(),chunk.data());assert(std::fabs(main.get(3)-float(mode)/5.f)<.0001f);}
    // THRU passes local stereo voice while the send continues independently.
    send.set(2,1);
    for(int b=0;b<20;++b){std::fill(vl.begin(),vl.end(),.2f);std::fill(vr.begin(),vr.end(),-.1f);send.process(vl.data(),vr.data(),512);}
    assert(std::fabs(vl[511]-.2f)<.0001f);assert(std::fabs(vr[511]+.1f)<.0001f);
    // Host callback order receiver-first and variable block sizes must not stall.
    for(int n:{32,64,96,128,192,256,512}){
        std::fill(il.begin(),il.end(),.2f);std::fill(ir.begin(),ir.end(),.2f);main.process(il.data(),ir.data(),n);
        std::fill(vl.begin(),vl.end(),.3f);std::fill(vr.begin(),vr.end(),.3f);send.process(vl.data(),vr.data(),n);
        for(int i=0;i<n;++i)assert(std::isfinite(il[i]));
    }
    std::cout<<"PASS: independent DSOs, bus ownership, multi-receiver routing, underrun, overrun, sample-rate mismatch, callback order, Mute/Thru, six modes, read-only meters and state persistence\n";
}
