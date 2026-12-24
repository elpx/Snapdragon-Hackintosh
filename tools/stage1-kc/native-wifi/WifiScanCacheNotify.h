// SPDX-License-Identifier: BSD-2-Clause-Patent
//
// WifiScanCacheNotify: host-testable policy for posting APPLE80211_M_SCAN_CACHE_UPDATED (15 / 0x0f)
// after a successful on-air scan with fresh BSS entries. CoreWiFi (CWFEventTypeScanCacheUpdated)
// and legacy CoreWLAN clients such as locationd consume the event to re-read the scan cache.
//
// The 100 ms delay after kEvScanDone (10) lets airportd finish reading kScanResult and commit the
// fresh entries to its daemon cache before locationd is told to look at it. Held/cached results,
// merged or failed scans, link-suppressed scans and scans without a fresh BSS entry stay silent.
#ifndef X1E_WIFI_SCAN_CACHE_NOTIFY_H
#define X1E_WIFI_SCAN_CACHE_NOTIFY_H

#include <stdbool.h>
#include <stdint.h>

#define X1E_A80211_EV_SCAN_CACHE_UPDATED 15u
#define X1E_WIFI_SCAN_CACHE_NOTIFY_DELAY_MS 100u

struct x1e_wifi_scan_cache_notify_state {
    bool pending;
    uint64_t fire_at_ms;
    uint64_t scheduled_count;
    uint64_t coalesced_count;
    uint64_t cancelled_count;
    uint64_t emitted_count;
};

static inline void x1e_wifi_scan_cache_notify_init(struct x1e_wifi_scan_cache_notify_state *st)
{
    st->pending = false;
    st->fire_at_ms = 0;
    st->scheduled_count = 0;
    st->coalesced_count = 0;
    st->cancelled_count = 0;
    st->emitted_count = 0;
}

// Arm or re-arm the delayed notification only when an actual on-air scan completed with at least
// one fresh BSS entry while the radio is on and the link is not suppressed. Repeated completions
// before the pending timer fires coalesce into one notification.
static inline bool x1e_wifi_scan_cache_notify_on_scan_done(struct x1e_wifi_scan_cache_notify_state *st,
                                                           bool on_air_completed,
                                                           bool has_fresh_bss,
                                                           bool power_on,
                                                           bool link_suppressed,
                                                           uint64_t now_ms,
                                                           uint32_t *out_delay_ms)
{
    if (!on_air_completed || !has_fresh_bss || !power_on || link_suppressed)
        return false;
    if (st->pending && now_ms < st->fire_at_ms)
        st->coalesced_count++;
    else
        st->scheduled_count++;
    st->pending = true;
    st->fire_at_ms = now_ms + X1E_WIFI_SCAN_CACHE_NOTIFY_DELAY_MS;
    if (out_delay_ms)
        *out_delay_ms = X1E_WIFI_SCAN_CACHE_NOTIFY_DELAY_MS;
    return true;
}

// Cancel any pending notification when the radio powers down.
static inline bool x1e_wifi_scan_cache_notify_on_power_off(struct x1e_wifi_scan_cache_notify_state *st)
{
    if (!st->pending)
        return false;
    st->pending = false;
    st->fire_at_ms = 0;
    st->cancelled_count++;
    return true;
}

// Consume a fired timer callback. Re-check power_on so a callback racing with power-off emits
// nothing, and ignore a stale callback whose pending state was already cancelled.
static inline bool x1e_wifi_scan_cache_notify_on_fire(struct x1e_wifi_scan_cache_notify_state *st,
                                                      bool power_on)
{
    const bool was_pending = st->pending;
    st->pending = false;
    st->fire_at_ms = 0;
    if (!was_pending || !power_on)
        return false;
    st->emitted_count++;
    return true;
}

#endif
