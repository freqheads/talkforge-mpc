// SPDX-License-Identifier: MIT
// TalkForge's experimental topology. No Waves algorithm or asset is included.
#pragma once
#include <dsp_lab/runtime_filters.hpp>
#include <dsp_lab/runtime_smoothing.hpp>
#include <dsp_lab/runtime_fft.hpp>
#include "../framework/dsp/oscillator.h"
#include <array>
#include <complex>
#include <cmath>
#include <algorithm>
namespace talkforge {
namespace rt=dsp_lab::runtime;
struct Stereo {float left=0,right=0;};
struct EngineSettings {
    float highPass=80,gate=-48,attack=5,release=140;
    float tune1=0,tune2=12,formant1=0,formant2=0,level1=0,level2=-12;
    int wave1=2,wave2=3;
    float fine1=0,fine2=7,width1=50,width2=50,pan1=-15,pan2=15;
    float focus=1800,resonance=1.4f,speed=10,dynamics=100;
    float dryVoice=-60,drySynth=-60,wet=0,sibilance=-18;
    int synthSource=0,noteSource=0,root=0,scale=0,chord=0,arp=0;
    float fixedNote=60,glide=35,tracking=.65f,arpRate=2;
    float lfoRate=.5f,lfoDepth=0,envDepth=0;
    int lfoTarget=0;
};
// Fixed vocal window / overlap-normalized autocorrelation, composed from DSP Lab FFT.
// Initial detector, deliberately scoped to monophonic voice, 65..1000 Hz.
class VocalNotes {
public:
    void prepare(float rate){rate_=rate;reset();}
    void reset(){history_.fill(0);head_=filled_=hop_=decimate_=0;sum_=0;note=60;confidence=0;}
    void process(float x){
        sum_+=x;
        if(++decimate_<2)return;
        decimate_=0;history_[head_]=sum_*.5f;sum_=0;head_=(head_+1)%1024;
        filled_=std::min(1024,filled_+1);
        if(++hop_<256||filled_<1024)return;
        hop_=0;float mean=0;for(float v:history_)mean+=v/1024.f;
        energy_[0]=0;
        for(int i=0;i<1024;++i){const float v=history_[(head_+i)%1024]-mean;data_[i]={v,0};energy_[i+1]=energy_[i]+v*v;}
        for(int i=1024;i<2048;++i)data_[i]={0,0};
        if(energy_[1024]<1e-7f){confidence=0;return;}
        fft_.run(data_);
        for(auto& z:data_)z={std::norm(z),0};
        fft_.run(data_,true);
        const int lo=std::max(2,int(rate_*.5f/1000.f)),hi=std::min(800,int(rate_*.5f/65.f));
        auto corr=[&](int lag){return 2.f*data_[lag].real()/std::max(1e-12f,energy_[1024-lag]+energy_[1024]-energy_[lag]);};
        float best=0;int peak=0;
        for(int lag=lo;lag<hi;++lag){const float c=corr(lag);if(c>best&&c>=corr(lag-1)&&c>corr(lag+1)){best=c;peak=lag;if(c>.92f)break;}}
        confidence=std::clamp(best,0.f,1.f);
        if(peak){const float a=corr(peak-1),b=corr(peak),c=corr(peak+1),den=a-2*b+c;
            const float delta=std::fabs(den)>1e-8f?std::clamp(.5f*(a-c)/den,-.5f,.5f):0;
            note=69.f+12.f*std::log2((rate_*.5f/(peak+delta))/440.f);}
    }
    float note=60,confidence=0;
private:
    rt::Radix2FFT<2048,float> fft_;
    std::array<std::complex<float>,2048> data_{};
    std::array<float,1024> history_{};
    std::array<float,1025> energy_{};
    int head_=0,filled_=0,hop_=0,decimate_=0;float rate_=48000,sum_=0;
};
class Engine {
    static constexpr int bands=32;
    struct Filter {
        float b0=0,b2=0,a1=0,a2=0,z1=0,z2=0;
        float tick(float x){return rt::biquadTransposed(x,b0,0.f,b2,a1,a2,z1,z2,1e-20f);}
        void set(float f,float q,float rate){const float w=6.28318530718f*f/rate,a=std::sin(w)/(2*q),inv=1/(1+a);b0=a*inv;b2=-b0;a1=-2*std::cos(w)*inv;a2=(1-a)*inv;}
        void reset(){z1=z2=0;}
    };
public:
    void prepare(double rate){rate_=float(rate);notes_.prepare(rate_);for(auto& layer:osc_)for(auto& o:layer)o.setSampleRate(rate_);focus_=-1;configure(EngineSettings{});reset();}
    void reset(){for(auto& f:analysis_)f.reset();for(auto& bank:synthesis_)for(auto& f:bank)f.reset();envelopes_.fill(0);notes_.reset();for(auto& layer:osc_)for(auto& o:layer)o.resetPhase();voiceEnv_=hpIn_=hpOut_=hpTone_=lfoPhase_=arpPhase_=0;tick_=0;midiNotes_.fill(0);midiCount_=0;serial_=0;midiNote_=60;pitch_=60;}
    void configure(const EngineSettings& s){
        s_=s;
        attack_=weight(std::max(.1f,s.attack));release_=weight(std::max(1.f,s.release));smooth_=weight(std::max(.1f,s.speed));glide_=weight(std::max(1.f,s.glide));
        gate_=gain(s.gate);hpPole_=std::exp(-6.28318530718f*s.highPass/rate_);
        if(s.focus!=focus_||s.resonance!=q_){focus_=s.focus;q_=s.resonance;
            const float upper=std::min(14000.f,rate_*.44f),middle=std::clamp(s.focus,200.f,upper*.8f);
            for(int i=0;i<bands;++i){const float f=i<16?80.f*std::pow(middle/80.f,float(i)/16.f):middle*std::pow(upper/middle,float(i-16)/15.f);frequencies_[i]=f;
                analysis_[i].set(f,std::clamp(s.resonance,0.3f,4.f),rate_);for(auto& bank:synthesis_)bank[i].set(f,std::clamp(s.resonance,.3f,4.f),rate_);}}
        for(auto& o:osc_[0]){o.setWave(s.wave1);o.setPulseWidth(s.width1*.01f);}
        for(auto& o:osc_[1]){o.setWave(s.wave2);o.setPulseWidth(s.width2*.01f);}
        level_[0]=gain(s.level1);level_[1]=gain(s.level2);dryV_=gain(s.dryVoice);dryS_=gain(s.drySynth);wet_=gain(s.wet);sib_=gain(s.sibilance);
    }
    // Last held MIDI note wins; releasing it falls back to the preceding held note.
    void midi(int status,int note,int velocity){
        if((status&0xf0)==0xb0&&(note==120||note==123)){midiNotes_.fill(0);midiCount_=0;return;}
        if(note<0||note>127)return;
        if((status&0xf0)==0x90&&velocity){midiNotes_[note]=++serial_;midiNote_=float(note);}
        else if((status&0xf0)==0x80||(status&0xf0)==0x90){midiNotes_[note]=0;unsigned newest=0;for(int i=0;i<128;++i)if(midiNotes_[i]>newest){newest=midiNotes_[i];midiNote_=float(i);}}
        midiCount_=0;for(auto n:midiNotes_)midiCount_+=n!=0;
    }
    Stereo process(float voice,Stereo external){
        voice=std::isfinite(voice)?voice:0;
        external.left=std::isfinite(external.left)?external.left:0;external.right=std::isfinite(external.right)?external.right:0;
        const float filtered=rt::dcBlock(voice,hpIn_,hpOut_,hpPole_);
        voiceEnv_=rt::asymmetricEnvelope(voiceEnv_,std::fabs(filtered),attack_,release_);
        const float gated=voiceEnv_>=gate_?filtered:0;
        notes_.process(gated);
        float target=s_.fixedNote;
        const bool midiSelected=s_.noteSource==2||(s_.noteSource==3&&midiCount_>0);
        if(midiSelected)target=midiNote_;
        else if(s_.noteSource!=1&&notes_.confidence>=s_.tracking)target=notes_.note;
        else if(s_.noteSource!=1)target=pitch_;
        target=mapNote(target);
        pitch_=rt::smooth(pitch_,target,glide_);
        const float lfo=std::sin(6.28318530718f*lfoPhase_)*s_.lfoDepth*.01f;
        lfoPhase_+=s_.lfoRate/rate_;lfoPhase_-=std::floor(lfoPhase_);
        const int chordNotes=s_.chord==0?1:s_.chord<3?2:3;
        arpPhase_+=s_.arpRate/rate_;
        arpPhase_-=chordNotes*std::floor(arpPhase_/chordNotes);
        if((tick_++&31)==0){
            const int chords[5][3]={{0,0,0},{0,12,0},{0,7,0},{0,4,7},{0,3,7}};
            const int step=int(arpPhase_);
            const float arp=s_.arp?float(chords[s_.chord][s_.arp==1?step:chordNotes-1-step]):0;
            for(int k=0;k<2;++k){const float tune=k?s_.tune2:s_.tune1,fine=k?s_.fine2:s_.fine1;
                for(int v=0;v<3;++v){const float interval=s_.arp?arp:float(chords[s_.chord][v]);
                    osc_[k][v].setFrequency(440.f*std::exp2((pitch_+tune+interval+fine*.01f+(s_.lfoTarget==1?lfo*2:0)-69)/12.f));}
                const float shift=(k?s_.formant2:s_.formant1)+(s_.lfoTarget==0?lfo*12:0)+s_.envDepth*std::min(1.f,voiceEnv_*4);
                const float ratio=std::exp2(-shift/12.f);
                for(int i=0;i<bands;++i){const float f=frequencies_[i]*ratio;int j=0;while(j<bands-2&&frequencies_[j+1]<f)++j;
                    mapIndex_[k][i]=j;mapFraction_[k][i]=std::clamp((f-frequencies_[j])/(frequencies_[j+1]-frequencies_[j]),0.f,1.f);}
                const float pan=std::clamp((k?s_.pan2:s_.pan1)*.01f+(s_.lfoTarget==2?lfo:0),-1.f,1.f);
                panL_[k]=std::sqrt((1-pan)*.5f);panR_[k]=std::sqrt((1+pan)*.5f);
            }
        }
        for(int i=0;i<bands;++i)envelopes_[i]=rt::asymmetricEnvelope(envelopes_[i],std::fabs(analysis_[i].tick(gated)),std::min(attack_,smooth_),std::min(release_,smooth_));
        float layer[2]{};
        const int voices=s_.arp||s_.chord==0?1:s_.chord<3?2:3;
        for(int k=0;k<2;++k)for(int v=0;v<3;++v){const float x=osc_[k][v].process();if(v<voices)layer[k]+=x/float(voices);}
        // A MIDI-only carrier is silent until note-on; spectral envelope may ring out.
        const float noteGate=midiSelected&&midiCount_==0?0.f:1.f;
        Stereo wet{},dry{};
        const float dynamics=std::pow(std::max(1e-6f,voiceEnv_),s_.dynamics*.01f)/std::max(voiceEnv_,1e-4f);
        for(int k=0;k<2;++k){
            const float left=s_.synthSource?external.left:layer[k]*noteGate,right=s_.synthSource?external.right:layer[k]*noteGate;
            float l=0,r=0;
            for(int i=0;i<bands;++i){const int j=mapIndex_[k][i];const float e=envelopes_[j]+mapFraction_[k][i]*(envelopes_[j+1]-envelopes_[j]);
                const float g=std::min(8.f,e*dynamics*.4f);l+=synthesis_[k*2][i].tick(left)*g;r+=synthesis_[k*2+1][i].tick(right)*g;}
            wet.left+=l*level_[k]*panL_[k];wet.right+=r*level_[k]*panR_[k];
            dry.left+=left*level_[k]*panL_[k];dry.right+=right*level_[k]*panR_[k];
        }
        const float consonant=filtered-(hpTone_+=.35f*(filtered-hpTone_));
        const float syllable=std::clamp(voiceEnv_*20.f,0.f,1.f);
        return {voice*dryV_+dry.left*dryS_*syllable+wet.left*wet_+consonant*sib_,voice*dryV_+dry.right*dryS_*syllable+wet.right*wet_+consonant*sib_};
    }
    float detectedNote()const{return notes_.note;}float confidence()const{return notes_.confidence;}
    const EngineSettings& settings()const{return s_;}
private:
    static float gain(float db){return db<=-60?0.f:std::pow(10.f,db*.05f);}
    float weight(float ms)const{return 1-std::exp(-1/(rate_*ms*.001f));}
    float mapNote(float n)const{
        if(s_.scale==0)return n;
        static constexpr int masks[]={4095,2741,1453,661};
        const int center=int(std::round(n)),mask=masks[s_.scale];
        for(int d=0;d<=6;++d)for(int sign:{-1,1}){const int candidate=center+sign*d,pc=((candidate-s_.root)%12+12)%12;if(mask&(1<<pc))return float(candidate);}
        return n;
    }
    EngineSettings s_{};VocalNotes notes_;std::array<std::array<mpc::dsp::PolyBlepOsc,3>,2> osc_{};
    std::array<Filter,bands> analysis_{};std::array<std::array<Filter,bands>,4> synthesis_{};
    std::array<float,bands> envelopes_{},frequencies_{};
    int mapIndex_[2][bands]{};float mapFraction_[2][bands]{};
    std::array<unsigned,128> midiNotes_{};unsigned serial_=0;int midiCount_=0;float midiNote_=60;
    float rate_=48000,focus_=-1,q_=0,attack_=0,release_=0,smooth_=0,glide_=0,gate_=0,hpPole_=0;
    float voiceEnv_=0,hpIn_=0,hpOut_=0,hpTone_=0,pitch_=60,lfoPhase_=0,arpPhase_=0;
    float level_[2]{},panL_[2]{},panR_[2]{},dryV_=0,dryS_=0,wet_=1,sib_=0;unsigned tick_=0;
};
} // namespace talkforge
