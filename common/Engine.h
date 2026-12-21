// SPDX-License-Identifier: MIT
// Deliberately a DSP SKELETON, not a DigiTech Talker emulation.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
namespace talkforge {
enum class Mode { NuVo, NuWah, TazMania, TalkBox, Alien, AutoTalk };
struct EngineSettings {
    Mode mode=Mode::NuVo;
    bool conditioning=false, preShaping=false, formantShaping=false;
    float highPass=80, gate=-48, attack=5, release=140;
    float lowCut=20, highCut=18000, drive=0, tone=0;
    float shift=0, tilt=0, emphasis=0, smoothing=0;
};
struct Stereo { float left=0,right=0; };
class Engine {
public:
    void prepare(double sampleRate) { rate_=float(sampleRate); reset(); }
    void reset() { envelope_=0; }
    void configure(const EngineSettings& settings) {
        settings_=settings;
        // Provisional level follower only. The original program attack/release,
        // analysis/synthesis filter banks and consonant handling are NOT known.
        attack_=1.f-std::exp(-1.f/(rate_*0.005f));
        release_=1.f-std::exp(-1.f/(rate_*0.14f));
    }
    Stereo process(float voice, Stereo carrier) {
        const float level=std::min(std::fabs(voice),1.f);
        envelope_+=(level>envelope_?attack_:release_)*(level-envelope_);
        switch(settings_.mode) {
            case Mode::NuVo: return nuVo(carrier);
            case Mode::NuWah: return nuWah(carrier);
            case Mode::TazMania: return tazMania(carrier);
            case Mode::TalkBox: return talkBox(carrier);
            case Mode::Alien: return alien(carrier);
            case Mode::AutoTalk: return autoTalk(carrier);
        }
        return {};
    }
    const EngineSettings& settings() const { return settings_; }
private:
    Stereo diagnosticEnvelope(Stereo x) const { const float g=std::min(4.f*envelope_,1.f); return {x.left*g,x.right*g}; }
    // TODO(mode-specific DSP): separate entry points keep the future algorithms
    // isolated. For this skeleton ALL SIX use the SAME diagnostic amplitude
    // follower. NuWah/TazMania/AutoTalk behavior is not implemented either.
    Stereo nuVo(Stereo x) { return diagnosticEnvelope(x); }
    Stereo nuWah(Stereo x) { return diagnosticEnvelope(x); }
    Stereo tazMania(Stereo x) { return diagnosticEnvelope(x); }
    Stereo talkBox(Stereo x) { return diagnosticEnvelope(x); }
    Stereo alien(Stereo x) { return diagnosticEnvelope(x); }
    Stereo autoTalk(Stereo x) { return diagnosticEnvelope(x); }
    float rate_=44100,envelope_=0,attack_=1,release_=1;
    EngineSettings settings_{};
};
// Cheap real input spectrum telemetry, not canned animation. A bank of
// bandpasses sampled once per block; coefficients change only in prepare().
class Analyzer {
public:
    static constexpr int bands=16, points=32;
    void prepare(double sampleRate) {
        rate_=float(sampleRate);
        for(int i=0;i<bands;++i) {
            const float f=std::min(120.f*std::pow(1.38f,float(i)),rate_*.44f);
            const float w=6.28318530718f*f/rate_,a=std::sin(w)/(2.f*2.f),inv=1.f/(1.f+a);
            filters_[i]={a*inv,0.f,-a*inv,-2.f*std::cos(w)*inv,(1.f-a)*inv,0,0};
        }
        clear();
    }
    void clear() { peak=0; levels.fill(0); wave.fill(0); for(auto& f:filters_)f.z1=f.z2=0; }
    void begin() { blockPeak_=0; sums_.fill(0); wave.fill(0); }
    void tick(float x,int offset,int frames) {
        x=std::isfinite(x)?x:0.f; blockPeak_=std::max(blockPeak_,std::fabs(x));
        wave[std::min(points-1,offset*points/std::max(1,frames))]=std::max(wave[std::min(points-1,offset*points/std::max(1,frames))],std::min(1.f,std::fabs(x)));
        for(int i=0;i<bands;++i) { auto& f=filters_[i]; const float y=f.b0*x+f.z1; f.z1=f.b1*x-f.a1*y+f.z2; f.z2=f.b2*x-f.a2*y; sums_[i]=std::max(sums_[i],std::fabs(y)); }
    }
    void end(int frames) {
        const float decay=std::exp(-float(frames)/(rate_*.15f));
        peak=std::max(blockPeak_,peak*decay);
        for(int i=0;i<bands;++i)levels[i]=std::max(sums_[i],levels[i]*decay);
    }
    float peak=0;
    std::array<float,bands> levels{};
    std::array<float,points> wave{};
private:
    struct Filter { float b0,b1,b2,a1,a2,z1,z2; };
    std::array<Filter,bands> filters_{};
    std::array<float,bands> sums_{};
    float rate_=44100,blockPeak_=0;
};
} // namespace talkforge
