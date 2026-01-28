# Phase 4: Scroll Engine - Validation Manual

This document provides step-by-step instructions for validating the Phase 4 implementation of the scroll engine.

## Prerequisites

1. Start the dev server:
   ```bash
   npm run dev
   ```

2. Navigate to the test page: http://localhost:5173/test-3d

---

## 4.1 Lenis Smooth Scrolling

### Test: Smooth scroll behavior

1. **Scroll with mouse wheel**
   - Scroll up and down using your mouse wheel
   - **Expected**: Scrolling should feel smooth and "buttery" with momentum
   - The scroll should decelerate gradually, not stop abruptly

2. **Scroll with trackpad**
   - Use two-finger scroll gesture on a trackpad
   - **Expected**: Similar smooth behavior with natural momentum

3. **Debug panel verification**
   - Check the "Scroll Engine" section in the debug overlay
   - **Expected**:
     - Status: "Ready"
     - Smooth: "Yes"
     - Lenis: "Active"

---

## 4.2 GSAP ScrollTrigger Integration

### Test: Scroll-to-progress mapping

1. **Scroll through the journey**
   - Slowly scroll from top to bottom
   - Watch the "Journey State" section in the debug panel

2. **Expected behavior**:
   - Progress bar fills smoothly from 0% to 100%
   - Progress value changes from 0.000 to 1.000
   - Phase transitions in order:
     - `LANDED_ORIGIN` → `HEATING` → `LIFTOFF` → `CRUISE` → `APPROACH` → `LANDING` → `LANDED_DEST`
   - Planet changes: Earth → Mars → Jupiter → Saturn
   - Heat value increases during HEATING phase, stays high during LIFTOFF/CRUISE, decreases during APPROACH/LANDING

3. **Scrub smoothness**
   - Stop scrolling mid-way through the page
   - **Expected**: The progress should smoothly "catch up" to your scroll position (scrub: 1.5)

---

## 4.3 Snap Points (Optional)

### Test: Snap to planet landings

1. **Enable snap points**
   - In the "Navigation" section, check the "Snap to planets" checkbox
   - The scroll engine will reinitialize

2. **Scroll between stops**
   - Scroll slowly between planets
   - When you reach near a planet's landing position, the scroll should "snap" to it

3. **Break away**
   - Continue scrolling past the snap point
   - **Expected**: You should be able to scroll away after a small threshold

4. **Disable for testing**
   - Uncheck "Snap to planets" for other tests

---

## 4.4 Accessibility Features

### Test: Keyboard Navigation

1. **Arrow keys**
   - Press `ArrowDown` or `ArrowRight`
   - **Expected**: Jumps to the next planet stop
   - Press `ArrowUp` or `ArrowLeft`
   - **Expected**: Jumps to the previous planet stop

2. **Page Up/Down**
   - Press `PageDown`
   - **Expected**: Jumps to next stop
   - Press `PageUp`
   - **Expected**: Jumps to previous stop

3. **Home/End**
   - Press `Home`
   - **Expected**: Jumps to beginning (Earth/About)
   - Press `End`
   - **Expected**: Jumps to end (Saturn/Contact)

4. **Navigation buttons**
   - Click "Prev" and "Next" buttons in the Navigation section
   - Click planet buttons (E, M, J, S) to jump directly to each planet

### Test: Reduced Motion

1. **Enable reduced motion in OS**
   - Windows: Settings → Accessibility → Visual effects → Animation effects → Off
   - macOS: System Preferences → Accessibility → Display → Reduce motion
   - Browser: Chrome DevTools → Rendering → Emulate CSS media feature prefers-reduced-motion

2. **Refresh the page**

3. **Check debug panel**
   - **Expected**:
     - Smooth: "No"
     - Reduced Motion: "Yes"
     - Lenis: "Disabled"

4. **Scroll behavior**
   - Scroll should now use native browser scrolling (no smooth interpolation)
   - This respects users who may experience motion sickness

5. **Re-enable motion**
   - Turn animation effects back on and refresh to restore smooth scrolling

---

## 4.5 Mobile Touch Handling

### Test on Mobile Device or Emulator

1. **Open Chrome DevTools**
   - Press F12 or Cmd+Option+I
   - Click the device toggle icon (phone/tablet icon)
   - Select a mobile device (e.g., iPhone 14 Pro, Pixel 7)

2. **Touch scroll simulation**
   - Click and drag to simulate touch scrolling
   - **Expected**: Smooth scrolling with momentum

3. **Pull-to-refresh prevention**
   - At the top of the page, try to drag down (pull-to-refresh gesture)
   - **Expected**: Should NOT trigger browser refresh, page stays in place

4. **Overscroll prevention**
   - Scroll to the very top or bottom
   - Try to scroll further
   - **Expected**: No elastic/bounce effect (overscroll-behavior: none)

### Test on Real Device (Recommended)

1. **Find your local IP**
   ```bash
   # Windows
   ipconfig
   # macOS/Linux
   ifconfig
   ```

2. **Access from mobile**
   - Navigate to `http://<your-ip>:5173/test-3d`
   - Test touch scrolling on actual device

---

## Visual Verification Checklist

| Feature | Status | Notes |
|---------|--------|-------|
| Lenis smooth scroll | ⬜ | |
| GSAP ticker sync | ⬜ | |
| ScrollTrigger progress mapping | ⬜ | |
| Snap points (optional) | ⬜ | |
| Arrow key navigation | ⬜ | |
| Page Up/Down navigation | ⬜ | |
| Home/End navigation | ⬜ | |
| Reduced motion detection | ⬜ | |
| Reduced motion fallback | ⬜ | |
| Pull-to-refresh prevention | ⬜ | |
| Overscroll prevention | ⬜ | |
| Navigation buttons | ⬜ | |
| Planet jump buttons | ⬜ | |

---

## Debug Information

The debug overlay shows real-time information:

- **Scroll Engine section**: Lenis/ScrollTrigger status
- **Journey State section**: Current progress, phase, planet, heat
- **Navigation section**: Jump controls and snap toggle

---

## Known Limitations

1. **Snap points are experimental** - May feel jarring with certain scroll speeds
2. **Screen reader testing** - Not yet fully tested with assistive technologies
3. **iOS Safari** - Should be tested on real device for full validation
4. **Heat animation skip** - Reduced motion doesn't yet skip heat-up animation (future enhancement)

---

## Troubleshooting

### Scroll not smooth
- Check if Lenis is "Active" in debug panel
- Check if browser has "Reduce motion" enabled
- Try hard refresh (Ctrl+Shift+R)

### ScrollTrigger not working
- Check browser console for errors
- Ensure `#journey-container` element exists
- Try resizing window to trigger recalculation

### Keyboard navigation not working
- Click on the page first (focus must be on the page, not an input)
- Check if you're focused on a text input

---

## Files Modified in Phase 4

- `src/lib/utils/scroll-engine.ts` - New scroll engine with Lenis + GSAP
- `src/routes/(standalone)/test-3d/+page.svelte` - Updated to use scroll engine
- `TODO.md` - Phase 4 items marked complete
