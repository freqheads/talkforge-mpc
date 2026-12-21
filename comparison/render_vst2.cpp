// TalkForge-specific native ABI adapter. DSP Lab owns process/float32 transport.
#include "../framework/mpc_vst2_abi.h"
#include <dlfcn.h>
#include <vector>
#include <cstdlib>
#include <iostream>
#include <cmath>
#include <cstring>
static VstIntPtr host(AEffect*,VstInt32 op,VstInt32,VstIntPtr,void*,float){return op==audioMasterVersion?2400:0;}
int main(int argc,char** argv){
    if(argc<5)return 2;
    const int rate=std::atoi(argv[2]),block=std::atoi(argv[3]);
    if(rate<8000||rate>192000||block<1||block>8192)return 2;
    void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib){std::cerr<<dlerror();return 3;}
    auto entry=reinterpret_cast<AEffect*(*)(audioMasterCallback)>(dlsym(lib,"VSTPluginMain"));if(!entry)return 4;
    AEffect* e=entry(host);if(!e||e->uniqueID!=0x46736e46||e->numInputs!=2||e->numOutputs!=2||e->numParams!=argc-4)return 5;
    auto call=[&](int op,int index=0,VstIntPtr value=0,void* ptr=nullptr,float opt=0){return e->dispatcher(e,op,index,value,ptr,opt);};
    call(effOpen);call(effSetSampleRate,0,0,nullptr,float(rate));call(effSetBlockSize,0,block);
    struct Controls{int count;float values[512];}controls{};controls.count=e->numParams;
    for(int i=0;i<controls.count;++i){controls.values[i]=std::strtof(argv[i+4],nullptr);if(!std::isfinite(controls.values[i]))return 6;}
    if(call(effVendorSpecific,0x4D506373,2,&controls)!=controls.count)return 7;
    float actual[512]{};call(effVendorSpecific,0x4D506373,3,actual);
    // Exclude read-only telemetry; its defaults are supplied only for ABI count.
    for(int i=0;i<controls.count;++i){int index=i;if(!call(effVendorSpecific,0x4D506373,4,&index)&&std::fabs(actual[i]-controls.values[i])>1e-3f)return 8;}
    call(effMainsChanged,0,1);
    std::cerr<<"TalkForge latency="<<e->initialDelay<<" samples; controls verified; fresh instance\n";
    std::vector<float> interleaved(block*2),left(block),right(block);float* channels[]={left.data(),right.data()};
    while(std::cin){
        std::cin.read(reinterpret_cast<char*>(interleaved.data()),block*2*sizeof(float));
        const auto bytes=std::cin.gcount();if(bytes%(2*sizeof(float)))return 9;
        const int n=int(bytes/(2*sizeof(float)));if(!n)break;
        for(int i=0;i<n;++i){left[i]=interleaved[2*i];right[i]=interleaved[2*i+1];}
        e->processReplacing(e,channels,channels,n);
        for(int i=0;i<n;++i){interleaved[2*i]=left[i];interleaved[2*i+1]=right[i];}
        std::cout.write(reinterpret_cast<char*>(interleaved.data()),n*2*sizeof(float));
    }
    call(effMainsChanged,0,0);call(effClose);dlclose(lib);return 0;
}
