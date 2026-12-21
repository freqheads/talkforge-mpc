// SPDX-License-Identifier: MIT
// Stereo mic track -> mono shared voice bus. Local output mute does not stop send.
#include "mpc_plugin.h"
#include "dsp/smoother.h"
#include "Parameters.h"
#include "../../../common/VoiceBus.h"
#include "../../../common/Engine.h"
#include <vector>
using namespace controls;
class TalkForgeSend final : public mpc::Plugin {
public:
    TalkForgeSend():mpc::Plugin(info()){controls::declare(*this);}
    static mpc::PluginInfo info(){mpc::PluginInfo p;p.name="TalkForge Send";p.vendor="FreqHeads";p.uniqueId=MPC_FOURCC('F','K','F','L');p.version=100;p.numInputs=p.numOutputs=2;return p;}
    void prepare(double rate,int maxBlock) override {
        rate_=rate;mono_.assign(std::max(maxBlock,512),0.f);analysis_.prepare(rate);
        gain_.setTime(10,rate);thru_.setTime(5,rate);reset();
    }
    void reset() override {
        bus_.releaseSender();analysis_.clear();gain_.snap(db(get(send)));thru_.snap(getInt(track_output)?1.f:0.f);
        for(int i=input_peak;i<controls::count;++i)publish(i,0);
    }
    void process(mpc::ProcessContext& c) override {
        if(c.numFrames<=0)return;
        const bool owns=bus_.selectSender(unsigned(getInt(bus)));
        gain_.setTarget(db(get(send)));thru_.setTarget(getInt(track_output)?1.f:0.f);
        analysis_.begin();float sentPeak=0;
        for(int base=0;base<c.numFrames;) {
            const int n=std::min(int(mono_.size()),c.numFrames-base);
            for(int i=0;i<n;++i){
                const int at=base+i;const float l=input(c,0,at),r=input(c,1,at);
                const float g=gain_.process(),th=thru_.process();
                mono_[i]=finite((l+r)*.5f*g);sentPeak=std::max(sentPeak,std::fabs(mono_[i]));
                analysis_.tick((l+r)*.5f,at,c.numFrames);
                if(c.numOutputs>0)c.outputs[0][at]=l*th;
                if(c.numOutputs>1)c.outputs[1][at]=r*th;
            }
            if(owns)bus_.publish(mono_.data(),unsigned(n),unsigned(rate_));
            base+=n;
        }
        analysis_.end(c.numFrames);
        publish(input_peak,std::min(1.f,analysis_.peak));publish(output_peak,owns?std::min(1.f,sentPeak):0.f);
        publish(connection,!bus_.available()?3.f:!owns?2.f:bus_.hasReceiver()?1.f:0.f);
        for(int i=0;i<16;++i)publish(band_0+i,owns?std::min(1.f,analysis_.levels[i]*4.f*gain_.value()):0.f);
        for(int i=0;i<32;++i)publish(voice_wave_0+i,analysis_.wave[i]);
    }
private:
    static float db(float x){return std::pow(10.f,x*.05f);}
    static float finite(float x){return std::isfinite(x)?x:0.f;}
    static float input(const mpc::ProcessContext& c,int ch,int i){return c.inputs&&ch<c.numInputs&&c.inputs[ch]?finite(c.inputs[ch][i]):0.f;}
    double rate_=44100;
    talkforge::VoiceBus bus_;
    talkforge::Analyzer analysis_;
    mpc::dsp::Smoother gain_,thru_;
    std::vector<float> mono_;
};
MPC_PLUGIN_ENTRY(TalkForgeSend)
