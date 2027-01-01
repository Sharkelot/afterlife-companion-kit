# Chibi alpha cut-out

`hands-out-cutout.png` is the owner's `hands-out-alpha-s91001.png` with its alpha repaired by [`tools/live2d/fix-chibi-alpha.py`](../../../tools/live2d/fix-chibi-alpha.py). The RGB pixels come from the paired `hands-out-s91001.png`; the script verifies that the owner's alpha file has identical RGB before processing. It does not use the white-background image or regenerate a matte.

`check.png` shows the repaired cut-out on black, the repaired cut-out on magenta, and the owner-provided alpha on magenta.

© Corey, all rights reserved — showcase only, make your own. This artwork is excluded from the MIT software license.

`fin-check.png` shows the repaired crop on magenta at left and the owner's alpha crop at right; each panel is source coordinates x=560–832, y=120–420.
