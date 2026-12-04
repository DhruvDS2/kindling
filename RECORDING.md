# Kindling demo loop (1600×1000 window, light theme)
1. Start: `make demo`, open http://localhost:4200/?screen=ready (Ready to buy, Feb 2, 2026, drawer closed). Off camera, open and close Marrow Landing Academy once so its usage panel is cached, then park the cursor off the table.
2. Money moment (3–4s): click the row "Marrow Landing Academy". The drawer slides in with score 90, Ready, and "Why it's ready": heavy student use 35/35, 6 active teachers 30/30, admin signed up 15/15.
3. Back to the first frame: click the drawer's "Esc" button (top right) with the mouse, then move the cursor off the table. Pressing the Esc key leaves a focus ring on the row.
4. Poster: http://localhost:4200/?screen=ready&school=s159 with the drawer open and the reasons showing.
5. Reset: `make demo-stop && make demo`
