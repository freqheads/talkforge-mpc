#include "../common/Resynth.h"
#include <cassert>
#include <iostream>
#include <limits>
#include <vector>
using namespace talkforge;
static std::vector<float> render(Engine& e,int n,float rate,float hz=220){
    std::vector<float> out;out.reserve(n);
    for(int i=0;i<n;++i){const float v=.2f*std::sin(6.28318530718f*hz*i/rate);const auto y=e.process(v,{v,v});assert(std::isfinite(y.left)&&std::isfinite(y.right));assert(std::fabs(y.left)<64);out.push_back(y.left);}
    return out;
}
static float energy(const std::vector<float>& x){float sum=0;for(auto v:x)sum+=v*v;return sum/x.size();}
int main(){
    for(float rate:{44100.f,48000.f,96000.f}){
        Engine e;e.prepare(rate);EngineSettings s;s.sibilance=-60;e.configure(s);
        for(int i=0;i<4096;++i){auto y=e.process(0,{});assert(y.left==0&&y.right==0);}
        e.reset();auto original=render(e,int(rate),rate);assert(energy(original)>1e-6f);
        const float expected=69+12*std::log2(220.f/440);assert(std::fabs(e.detectedNote()-expected)<.25f);assert(e.confidence()>.9f);
        e.reset();auto repeat=render(e,int(rate),rate);assert(original==repeat);
        s.formant1=9;s.formant2=-7;e.configure(s);e.reset();auto shifted=render(e,int(rate),rate);assert(shifted!=original);
        s.level1=s.level2=-60;e.configure(s);e.reset();auto muted=render(e,int(rate),rate);assert(energy(muted)==0);
        s=EngineSettings{};s.synthSource=1;s.sibilance=-60;e.configure(s);e.reset();
        for(int i=0;i<int(rate);++i){auto y=e.process(.2f*std::sin(.03f*i),{});assert(y.left==0&&y.right==0);}
        auto y=e.process(std::numeric_limits<float>::quiet_NaN(),{std::numeric_limits<float>::infinity(),0});assert(std::isfinite(y.left)&&std::isfinite(y.right));
        s=EngineSettings{};s.noteSource=2;s.drySynth=0;s.wet=-60;s.sibilance=-60;e.configure(s);e.reset();
        auto noMidi=render(e,4096,rate);assert(energy(noMidi)==0);
        e.midi(0x90,60,100);auto note=render(e,4096,rate);assert(energy(note)>1e-6f);
        e.midi(0x90,67,100);e.midi(0x80,67,0);auto held=render(e,4096,rate);assert(energy(held)>1e-6f);
        e.midi(0xb0,123,0);auto off=render(e,4096,rate);assert(energy(off)==0);
        // Silent right external channel stays silent when sibilance/dry voice disabled.
        s=EngineSettings{};s.synthSource=1;s.sibilance=-60;e.configure(s);e.reset();
        for(int i=0;i<4096;++i){const float x=.2f*std::sin(.07f*i);auto z=e.process(x,{x,0});assert(z.right==0);}
    }
    std::cout<<"PASS: resynthesis, vocal pitch, exact reset, formant change, layer mute, carrier isolation, nonfinite input, MIDI lifecycle at 44.1/48/96 kHz\n";
}
