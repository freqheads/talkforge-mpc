// SPDX-License-Identifier: MIT
// Same-host, same-process audio transport shared by independently loaded DSOs.
// All OS calls happen during construction/destruction, never in an audio callback.
#pragma once
#include <atomic>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <new>
#include <cstdio>
#include <unistd.h>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/stat.h>

namespace talkforge {
constexpr uint32_t kBusCount = 8, kRingSize = 16384;
static_assert(std::atomic<uint32_t>::is_always_lock_free, "Audio bus needs lock-free 32-bit atomics");
inline uint32_t floatBits(float value) { uint32_t bits; std::memcpy(&bits,&value,4); return bits; }
inline float bitsFloat(uint32_t bits) { float value; std::memcpy(&value,&bits,4); return value; }
struct AudioSlot {
    std::atomic<uint32_t> stamp{0xffffffffu}, sample{0};
};
struct alignas(64) BusData {
    std::atomic<uint32_t> owner{0}, published{0}, sampleRate{0}, receivers{0}, publishedOwner{0};
    AudioSlot ring[kRingSize];
};
struct SharedBuses {
    uint32_t magic = 0x54464231u, abi = 1;
    uint32_t clients = 0; // protected by flock, outside audio processing
    std::atomic<uint32_t> nextToken{1};
    BusData buses[kBusCount];
};
class VoiceBus {
public:
    VoiceBus() {
        std::snprintf(name_, sizeof(name_), "/freqheads-talkforge-v1-%u-%u", unsigned(getuid()), unsigned(getpid()));
        fd_ = shm_open(name_, O_RDWR | O_CREAT, 0600);
        if (fd_ < 0 || flock(fd_, LOCK_EX) != 0) return;
        struct stat st{};
        if (fstat(fd_, &st) != 0) { flock(fd_, LOCK_UN); return; }
        const bool fresh = st.st_size == 0;
        if ((fresh && ftruncate(fd_, sizeof(SharedBuses)) != 0) ||
            (!fresh && st.st_size != static_cast<off_t>(sizeof(SharedBuses)))) { flock(fd_, LOCK_UN); return; }
        void* memory = mmap(nullptr, sizeof(SharedBuses), PROT_READ | PROT_WRITE, MAP_SHARED, fd_, 0);
        if (memory == MAP_FAILED) { flock(fd_, LOCK_UN); return; }
        auto* region = static_cast<SharedBuses*>(memory);
        if (fresh) new (region) SharedBuses;
        if (region->magic != 0x54464231u || region->abi != 1) {
            munmap(memory, sizeof(SharedBuses)); flock(fd_, LOCK_UN); return;
        }
        region_ = region;
        ++region_->clients;
        token_ = region_->nextToken.fetch_add(1, std::memory_order_relaxed);
        if (!token_) token_ = region_->nextToken.fetch_add(1, std::memory_order_relaxed);
        flock(fd_, LOCK_UN);
    }
    ~VoiceBus() {
        releaseSender(); releaseReceiver();
        if (region_) {
            if (flock(fd_, LOCK_EX) == 0) {
                // Keep the small mapping name until process exit / OS cleanup. Unlinking
                // here races a simultaneous opener on another DSO. PID scopes sessions.
                if (region_->clients) --region_->clients;
                flock(fd_, LOCK_UN);
            }
            munmap(region_, sizeof(SharedBuses));
        }
        if (fd_ >= 0) close(fd_);
    }
    VoiceBus(const VoiceBus&) = delete;
    VoiceBus& operator=(const VoiceBus&) = delete;
    bool available() const { return region_ != nullptr; }
    bool selectSender(unsigned bus) {
        bus = std::min(bus, kBusCount-1);
        if (sender_ != int(bus)) { releaseSender(); sender_ = int(bus); }
        if (!region_) return false;
        auto& b = region_->buses[bus];
        uint32_t empty = 0;
        return b.owner.load(std::memory_order_acquire) == token_ ||
               b.owner.compare_exchange_strong(empty, token_, std::memory_order_acq_rel);
    }
    void releaseSender() {
        if (region_ && sender_ >= 0) {
            uint32_t mine = token_;
            if (region_->buses[sender_].owner.load(std::memory_order_acquire)==token_)
                region_->buses[sender_].publishedOwner.store(0,std::memory_order_release);
            region_->buses[sender_].owner.compare_exchange_strong(mine, 0, std::memory_order_acq_rel);
        }
        sender_ = -1;
    }
    void selectReceiver(unsigned bus) {
        bus = std::min(bus, kBusCount-1);
        if (receiver_ == int(bus)) return;
        releaseReceiver(); receiver_ = int(bus); seenOwner_ = 0; primed_ = false;
        if (region_) region_->buses[bus].receivers.fetch_add(1, std::memory_order_relaxed);
    }
    void releaseReceiver() {
        if (region_ && receiver_ >= 0) region_->buses[receiver_].receivers.fetch_sub(1, std::memory_order_relaxed);
        receiver_ = -1; primed_ = false;
    }
    bool hasReceiver() const {
        return region_ && sender_ >= 0 && region_->buses[sender_].receivers.load(std::memory_order_relaxed) != 0;
    }
    // Single writer per bus. A second sender fails explicitly instead of mixing
    // unpredictably. Audio samples and stamps are atomic: no seqlock data races.
    bool publish(const float* mono, unsigned frames, unsigned sampleRate) {
        if (!region_ || sender_ < 0 || frames > kRingSize) return false;
        auto& b = region_->buses[sender_];
        if (b.owner.load(std::memory_order_acquire) != token_) return false;
        uint32_t write = b.published.load(std::memory_order_relaxed);
        b.sampleRate.store(sampleRate, std::memory_order_relaxed);
        for (unsigned i=0;i<frames;++i) {
            auto& s = b.ring[(write+i) % kRingSize];
            s.stamp.store((write+i)^0x80000000u,std::memory_order_seq_cst);
            s.sample.store(floatBits(std::isfinite(mono[i]) ? mono[i] : 0.f),std::memory_order_seq_cst);
            s.stamp.store(write+i,std::memory_order_seq_cst);
        }
        b.published.store(write+frames,std::memory_order_release);
        b.publishedOwner.store(token_,std::memory_order_release);
        return true;
    }
    // Nonblocking, bounded, allocation-free. Missing / stale / mismatched-rate
    // data is zeroed. Independent receiver cursors allow one-to-many routing.
    unsigned receive(float* mono, unsigned frames, unsigned sampleRate) {
        std::fill_n(mono,frames,0.f);
        if (!region_ || receiver_ < 0) return 0;
        auto& b = region_->buses[receiver_];
        const auto owner = b.owner.load(std::memory_order_acquire);
        const auto end = b.published.load(std::memory_order_acquire);
        if (!owner || b.publishedOwner.load(std::memory_order_acquire) != owner || b.sampleRate.load(std::memory_order_relaxed) != sampleRate) {
            seenOwner_=0; primed_=false; return 0;
        }
        if (!primed_ || owner != seenOwner_) {
            // Subscribe at the current head. Never play a historic block when
            // a track joins, changes buses or the sender changes ownership.
            cursor_ = end;
            seenOwner_=owner; primed_=true;
            return 0;
        }
        uint32_t available = end-cursor_;
        if (available > kRingSize) { cursor_=end-std::min<uint32_t>(frames,kRingSize); available=end-cursor_; }
        const unsigned count = std::min<uint32_t>(frames,available);
        unsigned valid=0;
        for (unsigned i=0;i<count;++i) {
            auto& s = b.ring[cursor_%kRingSize];
            const auto before=s.stamp.load(std::memory_order_seq_cst);
            const auto bits=s.sample.load(std::memory_order_seq_cst);
            const auto after=s.stamp.load(std::memory_order_seq_cst);
            if (before==cursor_ && after==cursor_ && b.owner.load(std::memory_order_acquire)==owner) {
                mono[i]=bitsFloat(bits); ++valid;
            }
            ++cursor_;
        }
        return valid;
    }
private:
    SharedBuses* region_=nullptr;
    int fd_=-1, sender_=-1, receiver_=-1;
    char name_[96]{};
    uint32_t token_=0, seenOwner_=0, cursor_=0;
    bool primed_=false;
};
} // namespace talkforge
