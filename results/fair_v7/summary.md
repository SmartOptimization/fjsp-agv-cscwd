# Fair v4 summary (TR-LNS)

Proposed method: `tr_lns` (dynamic earliest-delivery AGV + job-level route, two-layer (S,M) search).

- V1: Best/Mean RPD 2.8053%/6.8387% (0/9/19); EX72=60: 2.8688%/6.9045%; L1 4/7, 9/70; wall 10.18s (L1 7.48s); Jia hits 18/280
- V2: Best/Mean RPD 1.9439%/4.5353% (0/14/14); EX72=60: 2.0083%/4.6007%; L1 5/7, 23/70; wall 7.66s (L1 7.41s); Jia hits 51/280
- V3: Best/Mean RPD 2.6941%/6.5384% (0/10/18); EX72=60: 2.7575%/6.6047%; L1 5/7, 16/70; wall 7.41s (L1 7.24s); Jia hits 28/280
- V4: Best/Mean RPD 1.8311%/4.4849% (0/13/15); EX72=60: 1.8925%/4.5498%; L1 5/7, 22/70; wall 7.53s (L1 7.28s); Jia hits 49/280
- ga: Best/Mean RPD 2.1071%/7.1191% (0/15/13); EX72=60: 2.1686%/7.1839%; L1 6/7, 10/70; wall 11.50s (L1 11.42s); Jia hits 25/280
- lns: Best/Mean RPD 1.8590%/4.5777% (0/14/14); EX72=60: 1.9225%/4.6430%; L1 6/7, 21/70; wall 10.43s (L1 7.40s); Jia hits 54/280

V4 vs V1 mean better/tie/worse (28, 0, 0), p=1.8743681000777662e-06
V4 vs V1 best better/tie/worse (11, 15, 2), p=0.007823694763538096
V4 vs V2 mean better/tie/worse (15, 2, 11), p=0.09714007378373252
V4 vs V2 best better/tie/worse (3, 23, 2), p=0.34154569915480437
V4 vs LNS mean better/tie/worse (14, 1, 13), p=0.3025245031113215
V4 vs LNS best better/tie/worse (2, 23, 3), p=0.6087360376299663
J08 V4 bests {'Layout1': 97.0, 'Layout2': 84.0, 'Layout3': 88.0, 'Layout4': 107.0}; V1 L1 95.0
Layout1 best RPD V1 1.2886 V4 1.1183
