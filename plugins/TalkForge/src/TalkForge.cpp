// SPDX-License-Identifier: MIT
// Voice from TalkForge Send + this track's stereo instrument -> dual-layer resynthesis -> output.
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
        const char* names[]={"Vocal Resynth","Octave Bloom","Fifth Circuit","Low Machine","Wide Pulse","External Carrier"};
        for(int i=0;i<6;++i){
            std::vector<float> values;for(int p=0;p<numParams();++p)values.push_back(param(p).def);
            values[controls::tune2]=i==2?7.f:i==3?-12.f:12.f;
            values[controls::formant1]=i==3?-4.f:0.f;
            values[controls::formant2]=i==1?3.f:0.f;
            values[controls::wave1]=i==4?3.f:2.f;
            values[controls::synth_source]=i==5?1.f:0.f;
            values[controls::voice_source]=i==5?1.f:0.f;
            addProgram(names[i],values);
        }
    }
    static mpc::PluginInfo info() {
        mpc::PluginInfo p; p.name="TalkForge";p.vendor="FreqHeads";p.uniqueId=MPC_FOURCC('F','s','n','F');p.version=200;p.numInputs=p.numOutputs=2;p.wantsMidi=true;return p;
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
        for(int i=input_peak;i<=carrier_wave_31;++i)publish(i,0);
        publish(detected_note,0);publish(pitch_confidence,0);
    }
    void process(mpc::ProcessContext& c) override {
        if(c.numFrames<=0)return;
        bus_.selectReceiver(unsigned(getInt(bus)));
        micGain_.setTarget(db(get(mic)));instrumentGain_.setTarget(db(get(instrument)));outputGain_.setTarget(db(get(output)));
        talkforge::EngineSettings s;
        s.highPass=get(high_pass);s.gate=get(gate);s.attack=get(attack);s.release=get(release);
        s.tune1=get(tune1);s.tune2=get(tune2);s.formant1=get(formant1);s.formant2=get(formant2);
        s.level1=get(level1);s.level2=get(level2);s.wave1=getInt(wave1);s.wave2=getInt(wave2);
        s.fine1=get(fine1);s.fine2=get(fine2);s.width1=get(width1);s.width2=get(width2);
        s.pan1=get(pan1);s.pan2=get(pan2);s.focus=get(focus);s.resonance=get(resonance);
        s.speed=get(speed);s.dynamics=get(dynamics);s.dryVoice=get(dry_voice);s.drySynth=get(dry_synth);s.wet=get(wet);s.sibilance=get(sibilance);
        s.synthSource=getInt(synth_source);s.noteSource=getInt(note_source);s.fixedNote=get(fixed_note);
        s.root=getInt(root);s.scale=getInt(scale);s.chord=getInt(chord);s.arp=getInt(arp);s.arpRate=get(arp_rate);
        s.glide=get(glide);s.tracking=get(tracking);s.lfoRate=get(lfo_rate);s.lfoDepth=get(lfo_depth);s.lfoTarget=getInt(lfo_target);s.envDepth=get(env_depth);
        engine_.configure(s);int midiEvent=0;
        voiceAnalysis_.begin();carrierAnalysis_.begin();float outPeak=0;unsigned received=0;
        for(int base=0;base<c.numFrames;) {
            const int n=std::min(int(voice_.size()),c.numFrames-base);
            const unsigned valid=bus_.receive(voice_.data(),unsigned(n),unsigned(rate_));received+=valid;
            for(int i=0;i<n;++i) {
                const int at=base+i;
                const float l=input(c,0,at),r=input(c,1,at);
                const float mg=micGain_.process(),ig=instrumentGain_.process(),og=outputGain_.process();
                while(midiEvent<c.numMidiEvents&&c.midi[midiEvent].sampleOffset<=at){const auto& e=c.midi[midiEvent++];engine_.midi(e.data[0],e.data[1],e.data[2]);}
                const float v=(getInt(voice_source)==0?(l+r)*.5f:voice_[i])*mg;
                talkforge::Stereo carrier{l*ig,r*ig};
                auto wet=engine_.process(v,carrier);
                if(getInt(voice_source)==1&&valid!=unsigned(n))wet=getInt(missing)==1?carrier:talkforge::Stereo{};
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
        publish(connection,getInt(voice_source)==0?1.f:!bus_.available()?3.f:received?1.f:0.f);
        publish(detected_note,engine_.detectedNote());publish(pitch_confidence,engine_.confidence());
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
