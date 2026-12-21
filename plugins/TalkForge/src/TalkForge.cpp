// SPDX-License-Identifier: MIT
// Voice from TalkForge Send + this track's stereo instrument -> DSP skeleton -> output.
#include "mpc_plugin.h"
#include "dsp/smoother.h"
#include "Parameters.h"
#include "../../../common/VoiceBus.h"
#include "../../../common/Engine.h"
#include <vector>
using namespace controls;
class TalkForge final : public mpc::Plugin {
public:
    TalkForge():mpc::Plugin(info()) {
        controls::declare(*this);
        const char* names[]={"NuVo","NuWah","TazMania","TalkBox","Alien","AutoTalk"};
        for(int i=0;i<6;++i)addProgram(names[i],{-1.f,-6.f,-9.f,float(i)});
    }
    static mpc::PluginInfo info() {
        mpc::PluginInfo p; p.name="TalkForge";p.vendor="FreqHeads";p.uniqueId=MPC_FOURCC('F','s','n','F');p.version=100;p.numInputs=p.numOutputs=2;return p;
    }
    void prepare(double rate,int maxBlock) override {
        rate_=rate; voice_.assign(std::max(maxBlock,512),0.f);
        engine_.prepare(rate);voiceAnalysis_.prepare(rate);carrierAnalysis_.prepare(rate);
        for(auto* s:{&micGain_,&instrumentGain_,&outputGain_})s->setTime(10,rate);
        reset();
    }
    void reset() override {
        engine_.reset();voiceAnalysis_.clear();carrierAnalysis_.clear();
        micGain_.snap(db(get(mic)));instrumentGain_.snap(db(get(instrument)));outputGain_.snap(db(get(output)));
        bus_.releaseReceiver();
        for(int i=input_peak;i<controls::count;++i)publish(i,0);
    }
    void process(mpc::ProcessContext& c) override {
        if(c.numFrames<=0)return;
        bus_.selectReceiver(unsigned(getInt(bus)));
        micGain_.setTarget(db(get(mic)));instrumentGain_.setTarget(db(get(instrument)));outputGain_.setTarget(db(get(output)));
        talkforge::EngineSettings s;
        s.mode=talkforge::Mode(getInt(mode));s.conditioning=getBool(conditioning);s.preShaping=getBool(pre_shaping);s.formantShaping=getBool(shaping);
        s.highPass=get(high_pass);s.gate=get(gate);s.attack=get(attack);s.release=get(release);
        s.lowCut=get(low_cut);s.highCut=get(high_cut);s.drive=get(drive);s.tone=get(tone);
        s.shift=get(shift);s.tilt=get(tilt);s.emphasis=get(emphasis);s.smoothing=get(smoothing);engine_.configure(s);
        voiceAnalysis_.begin();carrierAnalysis_.begin();float outPeak=0;unsigned received=0;
        for(int base=0;base<c.numFrames;) {
            const int n=std::min(int(voice_.size()),c.numFrames-base);
            const unsigned valid=bus_.receive(voice_.data(),unsigned(n),unsigned(rate_));received+=valid;
            for(int i=0;i<n;++i) {
                const int at=base+i;
                const float l=input(c,0,at),r=input(c,1,at);
                const float mg=micGain_.process(),ig=instrumentGain_.process(),og=outputGain_.process();
                const float v=voice_[i]*mg;
                talkforge::Stereo carrier{l*ig,r*ig};
                auto wet=engine_.process(v,carrier);
                if(valid!=unsigned(n))wet=getInt(missing)==1?carrier:talkforge::Stereo{};
                const float ol=finite(wet.left*og),orr=finite(wet.right*og);
                if(c.numOutputs>0)c.outputs[0][at]=ol;
                if(c.numOutputs>1)c.outputs[1][at]=orr;
                voiceAnalysis_.tick(v,at,c.numFrames);carrierAnalysis_.tick((carrier.left+carrier.right)*.5f,at,c.numFrames);
                outPeak=std::max(outPeak,std::max(std::fabs(ol),std::fabs(orr)));
            }
            base+=n;
        }
        voiceAnalysis_.end(c.numFrames);carrierAnalysis_.end(c.numFrames);
        publish(input_peak,std::min(1.f,voiceAnalysis_.peak));publish(instrument_peak,std::min(1.f,carrierAnalysis_.peak));publish(output_peak,std::min(1.f,outPeak));
        publish(connection,!bus_.available()?3.f:received?1.f:0.f);
        for(int i=0;i<16;++i)publish(band_0+i,std::min(1.f,voiceAnalysis_.levels[i]*4.f));
        for(int i=0;i<32;++i){publish(voice_wave_0+i,voiceAnalysis_.wave[i]);publish(carrier_wave_0+i,carrierAnalysis_.wave[i]);}
    }
private:
    static float db(float x){return std::pow(10.f,x*.05f);}
    static float finite(float x){return std::isfinite(x)?x:0.f;}
    static float input(const mpc::ProcessContext& c,int ch,int i){return c.inputs&&ch<c.numInputs&&c.inputs[ch]?finite(c.inputs[ch][i]):0.f;}
    double rate_=44100;
    talkforge::VoiceBus bus_;
    talkforge::Engine engine_;
    talkforge::Analyzer voiceAnalysis_,carrierAnalysis_;
    mpc::dsp::Smoother micGain_,instrumentGain_,outputGain_;
    std::vector<float> voice_;
};
MPC_PLUGIN_ENTRY(TalkForge)
