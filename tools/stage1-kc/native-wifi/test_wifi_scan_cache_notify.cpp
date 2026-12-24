// SPDX-License-Identifier: MIT
// Host test for the Apple80211 SCAN_CACHE_UPDATED (event 15) notification policy.
#include "WifiScanCacheNotify.h"

#include <cassert>
#include <cstdio>

static void testConstants()
{
    static_assert(X1E_A80211_EV_SCAN_CACHE_UPDATED == 15u, "APPLE80211_M_SCAN_CACHE_UPDATED is 0x0f");
    static_assert(X1E_WIFI_SCAN_CACHE_NOTIFY_DELAY_MS == 100u, "100 ms lets airportd commit the scan batch");
}

static void testSuccessfulScanSchedulesAndFires()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 0;
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 1000, &delay));
    assert(delay == 100u);
    assert(st.pending);
    assert(st.fire_at_ms == 1100);
    assert(st.scheduled_count == 1);
    assert(st.coalesced_count == 0);

    assert(x1e_wifi_scan_cache_notify_on_fire(&st, true));
    assert(!st.pending);
    assert(st.fire_at_ms == 0);
    assert(st.emitted_count == 1);
}

static void testNoFreshBssNeverSchedules()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 999;
    assert(!x1e_wifi_scan_cache_notify_on_scan_done(&st, true, false, true, false, 2000, &delay));
    assert(delay == 999);
    assert(!st.pending);
    assert(st.scheduled_count == 0);
    assert(!x1e_wifi_scan_cache_notify_on_fire(&st, true));
    assert(st.emitted_count == 0);
}

static void testCachedHeldAndIncompleteScansNeverSchedule()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 0;
    // Cached/held-result scan paths do not complete an on-air scan, even if old BSS entries exist.
    assert(!x1e_wifi_scan_cache_notify_on_scan_done(&st, false, true, true, false, 3000, &delay));
    // A merged/failed scan where nw_wifi_stats.scans did not advance is not a completion.
    assert(!x1e_wifi_scan_cache_notify_on_scan_done(&st, false, false, true, false, 3000, &delay));
    assert(!st.pending);
    assert(st.scheduled_count == 0);
}

static void testPowerAndLinkGates()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 0;
    assert(!x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, false, false, 4000, &delay));
    assert(!x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, true, 4000, &delay));
    assert(!st.pending);
    assert(st.scheduled_count == 0);
}

static void testBackToBackScansCoalesce()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 0;
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 5000, &delay));
    assert(st.scheduled_count == 1);
    assert(st.coalesced_count == 0);

    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 5050, &delay));
    assert(delay == 100u);
    assert(st.scheduled_count == 1);
    assert(st.coalesced_count == 1);
    assert(st.fire_at_ms == 5150);

    assert(x1e_wifi_scan_cache_notify_on_fire(&st, true));
    assert(st.emitted_count == 1);
    assert(!st.pending);

    // After firing, a later scan starts a fresh schedule.
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 5200, &delay));
    assert(st.scheduled_count == 2);
    assert(st.coalesced_count == 1);

    // Once the pending deadline has expired, a new completion is a new schedule, not a coalesce.
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 5300, &delay));
    assert(st.scheduled_count == 3);
    assert(st.coalesced_count == 1);
}

static void testPowerOffCancelsAndSuppressesRace()
{
    x1e_wifi_scan_cache_notify_state st{};
    x1e_wifi_scan_cache_notify_init(&st);

    uint32_t delay = 0;
    // Pending notification is cancelled on power off, and a stale callback cannot emit.
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 6000, &delay));
    assert(x1e_wifi_scan_cache_notify_on_power_off(&st));
    assert(!st.pending);
    assert(st.cancelled_count == 1);
    assert(!x1e_wifi_scan_cache_notify_on_power_off(&st));
    assert(st.cancelled_count == 1);
    assert(!x1e_wifi_scan_cache_notify_on_fire(&st, true));
    assert(st.emitted_count == 0);

    // Callback racing with power off is cleared but suppresses the emit.
    assert(x1e_wifi_scan_cache_notify_on_scan_done(&st, true, true, true, false, 6100, &delay));
    assert(!x1e_wifi_scan_cache_notify_on_fire(&st, false));
    assert(!st.pending);
    assert(st.emitted_count == 0);
}

int main()
{
    testConstants();
    testSuccessfulScanSchedulesAndFires();
    testNoFreshBssNeverSchedules();
    testCachedHeldAndIncompleteScansNeverSchedule();
    testPowerAndLinkGates();
    testBackToBackScansCoalesce();
    testPowerOffCancelsAndSuppressesRace();
    std::printf("test_wifi_scan_cache_notify: ALL_PASSED\n");
    return 0;
}
