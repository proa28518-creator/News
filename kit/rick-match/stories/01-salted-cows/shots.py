import math
"""01 salted cows: the 30 shots as data (set coords, see sets.py). Pure Python: read by cards.py (painting the people) and
build_shot.py (Blender). One test frame per shot = the key moment of that shot.
cam: loc, at, lens (mm), f (f-stop; None = no DOF), focus (point the lens focuses on; default = at)
cards: role ('he', 'buyer', 'hand1'.. or 'x<seed>' for an extra), expr (cast.EXPR key or dict), pose (cards.POSES key),
       at (x, y) feet on the ground, h (metres, feet to the top of the head), flip (mirror), z (lift off the ground)
cows: hero cows built live: seed, at (x, y[, z]), yaw (deg, 0 = facing +X), action, frame, bloat, skinny, tail_up, tongue, pitch
fx: extra one-off things for that frame"""

CORRAL = "corral"; RIVER = "river"; MARKET = "market"; ROAD = "road"; HALL = "exchange"; BELLY = "belly"

SHOTS = {
    # ---------------------------------------------------------------- S1 corral, dusk (r2: HE inside one wide pen, dumping toward the lens)
    # r3 (user): the salt is in a wheelbarrow - HE heaves it over, the barrow rolls onto its side and the salt pours out toward the lens
    1: dict(set=CORRAL, opt=dict(time="dusk", barrow=68.0, wagon_load=0.7, salt=0.4, cart=(1.77, 1.18), cart_rot=73.0, herd_n=40, herd_mode="salt"),
            cam=dict(loc=(4.3, -1.1, 1.6), at=(0.58, 2.25, 0.95), lens=24, f=8.0),
            cards=[dict(role="he", expr="sly", pose="heave", at=(0.86, 1.46), h=1.9),
                   dict(role="hand1", expr="laugh", pose="laugh_point", at=(-1.8, 5.6), h=1.85),
                   dict(role="hand2", expr="buckgrin", pose="hands_hips", at=(1.6, 7.2), h=1.85, flip=True)],
            fx=["salt_stream"]),
    # r3 clip of S1 (anim_s01.py): HE walks the big barrow in toward the lens, sets it down, heaves it over to his right;
    # it slams down on its side and the salt pours out into the pile in one move. Cards 0-2 walk cycle, 3 heave.
    101: dict(set=CORRAL, opt=dict(time="dusk", barrow="anim", wagon_load=2.3, cart=(1.6, 3.6), cart_rot=-20.0, herd_n=40, herd_mode="salt"),
              cam=dict(loc=(4.6, -1.6, 1.6), at=(0.9, 3.2, 0.75), lens=26, f=8.0),
              cam_end=dict(loc=(4.0, -0.9, 1.45), at=(0.9, 2.9, 0.6)),
              cards=[dict(role="he", expr="grin", pose="push_a", h=2.45),
                     dict(role="he", expr="grin", pose="push_pass", h=2.45),
                     dict(role="he", expr="grin", pose="push_b", h=2.45),
                     dict(role="he", expr="shout", pose="heave", h=2.45),
                     dict(role="hand1", expr="laugh", pose="laugh_point", at=(-3.6, 8.6), h=1.85),
                     dict(role="hand2", expr="buckgrin", pose="slap_knee", at=(0.6, 8.6), h=1.85, flip=True),
                     dict(role="he", expr="proud", pose="hands_hips", h=2.45)]),
    2: dict(set=CORRAL, opt=dict(time="dusk", barrow=96.0, wagon_load=0.0, salt=0.6, cart=(1.77, 1.18), cart_rot=73.0, herd_n=55, pasture=True, bright=0.4),
            cam=dict(loc=(-13.0, -15.0, 9.0), at=(-2.0, 10.0, 0.0), lens=22, f=8.0),
            cards=[dict(role="he", expr="smirk", pose="hands_hips", at=(0.2, 1.4), h=1.9),
                   dict(role="hand1", expr="laugh", pose="laugh_point", at=(-1.8, 5.6), h=1.85),
                   dict(role="hand2", expr="buckgrin", pose="hands_hips", at=(1.6, 7.2), h=1.85, flip=True),
                   dict(role="hand3", expr="laugh", pose="slap_knee", at=(-20.5, 1.0), h=1.8)]),
    # ---------------------------------------------------------------- S2 campfire by the barn
    3: dict(set=CORRAL, opt=dict(time="campfire", campfire_on=True, salt=1.0, herd_n=50),
            cam=dict(loc=(-21.2, -4.9, 1.7), at=(-24.1, 0.8, 1.45), lens=30, f=4.0, focus=(-24.0, 0.8, 1.3)),
            cards=[dict(role="hand1", expr="laugh", pose="belly_laugh", at=(-25.7, 0.5), h=1.85),
                   dict(role="hand2", expr="buckgrin", pose="laugh_point", at=(-24.1, 1.3), h=1.9),
                   dict(role="hand3", expr="laugh", pose="slap_knee", at=(-22.5, 0.3), h=1.82)]),
    4: dict(set=CORRAL, opt=dict(time="campfire", campfire_on=True, salt=1.0, herd_n=50),
            cam=dict(loc=(-22.7, -2.3, 1.75), at=(-24.1, 1.3, 1.55), lens=45, f=2.8, focus=(-24.1, 1.3, 1.6)),
            cards=[dict(role="hand2", expr="shout", pose="point_can", at=(-24.1, 1.3), h=1.9),
                   dict(role="hand1", expr="laugh", pose="belly_laugh", at=(-25.9, 1.9), h=1.85)]),
    5: dict(set=CORRAL, opt=dict(time="campfire", campfire_on=True, salt=1.0, herd_n=50),
            cam=dict(loc=(-21.5, -4.2, 1.8), at=(-24.06, 0.12, 1.45), lens=35, f=2.8, focus=(-23.74, 0.3, 1.6)),
            cards=[dict(role="he", expr="sly", pose="toothpick", at=(-23.74, 0.3), h=1.9),
                   dict(role="hand3", expr="laugh", pose="belly_laugh", at=(-22.23, -1.82), h=1.82)]),
    # ---------------------------------------------------------------- S3 corral, night (r2: lit so the farm reads)
    6: dict(set=CORRAL, opt=dict(time="night", herd_mode="bellow", salt=0.45, herd_n=45),
            cam=dict(loc=(-6.4, 0.6, 1.9), at=(-2.6, 8.6, 1.1), lens=26, f=5.6),
            cows=[dict(seed=2, at=(-3.6, 6.4), yaw=-110, action="Idle_2", frame=24, tongue=1.0, skinny=1.0),
                  dict(seed=5, at=(-5.8, 7.2), yaw=-70, action="Idle", frame=30, tongue=1.0, skinny=1.0),
                  dict(seed=0, at=(-1.4, 7.6), yaw=-120, action="Idle_2", frame=10, tongue=1.0, skinny=1.0)],
            cards=[dict(role="he", expr="smirk", pose="hands_hips", at=(-5.7, 4.1), h=1.9)]),
    7: dict(set=CORRAL, opt=dict(time="night", herd_mode="bellow", salt=0.45, herd_n=45),
            cam=dict(loc=(10.0, 4.2, 1.65), at=(14.8, 10.0, 0.95), lens=35, f=4.0),
            cows=[dict(seed=3, at=(14.6, 9.6), yaw=10, action="Idle_Headlow", frame=30, tongue=1.0, skinny=1.0),
                  dict(seed=6, at=(13.6, 12.2), yaw=30, action="Eating", frame=30, tongue=1.0, skinny=1.0),
                  dict(seed=1, at=(16.1, 7.6), yaw=-25, action="Idle_Headlow", frame=36, tongue=1.0, skinny=1.0)],
            fx=["bucket_tip:13.9,6.2"]),
    8: dict(set=CORRAL, opt=dict(time="night", herd_mode="bellow", salt=0.45, herd_n=45, lantern_at=(-5.6, -2.3, 0.0)),
            cam=dict(loc=(-1.0, -2.5, 1.45), at=(-4.2, -0.8, 1.0), lens=32, f=2.8, focus=(-4.2, -1.2, 1.0)),
            cards=[dict(role="hand3", expr="horror", pose="sit_wake", at=(-4.3, -1.7), h=1.82)],
            cows=[dict(seed=7, at=(-4.0, 0.35), yaw=-95, action="Idle_Headlow", frame=18, tongue=1.0, skinny=1.0)]),   # r3c: back 0.65 - the bigger cow hid his face
    # ---------------------------------------------------------------- S6 market (the flash-forward)
    9: dict(set=MARKET, opt=dict(needle=0.0),
            cam=dict(loc=(-0.6, -9.2, 1.8), at=(-1.8, -1.6, 1.85), lens=35, f=4.0, focus=(-1.9, -1.8, 1.6)),
            cards=[dict(role="buyer", expr="proud", pose="tap_count", at=(-1.9, -1.8), h=1.85),
                   dict(role="x3", expr="smirk", pose="stand", at=(-6.2, 5.1), h=1.8), dict(role="x5", expr="grin", pose="stand", at=(-0.6, 4.0), h=1.75),
                   dict(role="x6", expr="grin", pose="hands_hips", at=(-1.9, 9.8), h=1.8, flip=True), dict(role="x7", expr="smirk", pose="stand", at=(0.9, 12.3), h=1.75, flip=True),
                   dict(role="x8", expr="laugh", pose="laugh_point", at=(-6.0, 11.2), h=1.8)]),
    10: dict(set=MARKET, opt=dict(needle=0.0),
             cam=dict(loc=(3.4, -0.9, 2.95), at=(-2.84, 0.0, 2.95), lens=85, f=2.8, focus=(-2.84, 0.0, 2.95))),
    # ---------------------------------------------------------------- back to S3 night
    11: dict(set=CORRAL, opt=dict(time="night", herd_mode="mill", salt=0.45, skinny=1.0, herd_n=45),
             cam=dict(loc=(-4.6, 3.6, 1.5), at=(-5.4, 8.8, 0.85), lens=42, f=2.8, focus=(-5.4, 8.8, 1.0)),
             cows=[dict(seed=4, at=(-5.4, 8.8), yaw=200, action="Idle", frame=20, skinny=1.0)]),
    12: dict(set=CORRAL, opt=dict(time="night", herd_mode="mill", salt=0.45, skinny=1.0, herd_n=60),
             cam=dict(loc=(-8.6, -0.6, 2.3), at=(1.0, 13.0, 0.7), lens=24, f=5.6),
             cows=[dict(seed=1, at=(-4.4, 5.2), yaw=-40, action="Walk", frame=12, skinny=1.0)],
             cards=[dict(role="hand1", expr="horror", pose="stand", at=(-10.6, 2.6), h=1.85)]),
    # ---------------------------------------------------------------- S4 river gate, dawn
    # r3c (user: "make it to where... you see him kick down the gate"): 3/4 side-on so his boot meets the gate, the gate
    # leaf tipping over off its hinges, splinters + dust flying; the herd crowding behind him
    13: dict(set=RIVER, opt=dict(gate_open=0.0, gate_fall=0.6, kick_at=(1.55, 0.36, 0.68), herd_mode="wait", herd_n=40),
             cam=dict(loc=(4.2, -3.0, 1.3), at=(1.2, -0.2, 0.85), lens=24, f=8.0, focus=(1.1, -0.4, 0.9)),
             cards=[dict(role="he", expr="shout", pose="kick", at=(1.08, -0.14), h=1.9),
                    dict(role="hand1", expr="laugh", pose="arms_up", at=(-1.3, -0.4), h=1.85),
                    dict(role="hand2", expr="buckgrin", pose="laugh_point", at=(-0.2, -1.0), h=1.85)],
             cows=[dict(seed=0, at=(-3.6, -2.6), yaw=60, action="Idle", frame=10, skinny=1.0, tongue=1.0),
                   dict(seed=3, at=(-0.4, -3.6), yaw=85, action="Idle_2", frame=24, skinny=1.0, tongue=1.0)]),
    # ---------------------------------------------------------------- S5 river: in, drink, drain
    14: dict(set=RIVER, opt=dict(gate_open=1.6, herd_mode="charge", herd_n=36, fill=3.0, ripples=[(-2.0, 6.6, 1.0), (1.6, 6.0, 0.9), (-4.4, 7.6, 1.0), (3.4, 7.8, 0.8)]),
             cam=dict(loc=(-7.0, 14.6, 1.55), at=(-1.0, 5.6, -0.1), lens=26, f=5.6),
             cows=[dict(seed=2, at=(-2.0, 6.4, -1.0), yaw=95, action="Gallop", frame=6, skinny=1.0), dict(seed=5, at=(1.6, 5.8, -0.75), yaw=88, action="Gallop", frame=12, skinny=1.0),
                   dict(seed=6, at=(-4.4, 7.4, -1.15), yaw=100, action="Gallop", frame=2, skinny=1.0)],
             cards=[dict(role="hand3", expr="laugh", pose="arms_up", at=(6.4, 1.6), h=1.82)],
             fx=["splash:-2.0,7.4,1.2", "splash:-4.4,8.6,0.9", "splash:1.6,7.0,0.8"]),
    15: dict(set=RIVER, opt=dict(gate_open=1.6, herd_mode="charge", herd_n=30, ripples=[(-1.0, 9.4, 1.4)]),
             cam=dict(loc=(-5.8, 13.5, 0.6), at=(-1.2, 8.2, 0.65), lens=35, f=4.0, focus=(-1.2, 8.4, 1.0)),
             cows=[dict(seed=3, at=(-1.2, 8.4, 0.45), yaw=100, action="Jump_toIdle", frame=6, pitch=-18, tongue=0.6, skinny=1.0)],
             fx=["splash:-1.0,9.4,0.9"]),
    16: dict(set=RIVER, opt=dict(gate_open=1.6, herd_mode="charge", herd_n=24, herd_ymax=4.8, water=0.4, fish_n=3,
                                 ripples=[(-3.0 + 1.5 * k, 6.95, 0.6) for k in range(5)]),
             cam=dict(loc=(0.4, 11.4, -0.55), at=(0.0, 6.3, -0.75), lens=40, f=2.8, focus=(0.0, 6.6, -0.6)),
             cows=[dict(seed=k, at=(-3.0 + 1.5 * k, 6.1 + (k % 2) * 0.25), yaw=90 + (k - 2) * 4, action="Idle_Headlow", frame=36 + k * 3, bloat=0.5) for k in range(5)]),
    17: dict(set=RIVER, opt=dict(gate_open=1.6, herd_mode="charge", herd_n=20, bloat=1.0, herd_ymax=4.8, water=0.0, fish_n=6),
             cam=dict(loc=(0.6, 13.6, 0.45), at=(0.0, 7.4, -0.75), lens=28, f=5.6, focus=(0.0, 7.4, -0.6)),
             cows=[dict(seed=k, at=(-3.6 + 2.4 * k, 7.6 + (k % 2) * 0.7), yaw=(0 if k % 2 else 180) + 8, action="Idle", frame=8 + 6 * k, bloat=1.0) for k in range(4)],
             cards=[dict(role="hand1", expr="shock", pose="arms_up", at=(2.3, 3.3), h=1.85)]),
    # ---------------------------------------------------------------- S6 market
    18: dict(set=MARKET, opt=dict(needle=600.0, herd_n=16),
             cam=dict(loc=(0.6, -8.6, 1.85), at=(-0.2, -1.0, 1.2), lens=28, f=8.0),
             cows=[dict(seed=0, at=(0.2, 0.0, 0.33), yaw=180, action="Walk", frame=8, bloat=1.0),
                   dict(seed=2, at=(3.6, 0.1, 0.12), yaw=180, action="Walk", frame=16, bloat=1.0),
                   dict(seed=4, at=(6.6, -0.2, 0.0), yaw=176, action="Walk", frame=24, bloat=1.0)],
             cards=[dict(role="buyer", expr="proud", pose="tap_count", at=(-2.2, -2.2), h=1.85), dict(role="he", expr="sly", pose="hands_hips", at=(-0.4, -2.6), h=1.85),
                    dict(role="x9", expr="laugh", pose="laugh_point", at=(-3.3, 4.1), h=1.8), dict(role="x10", expr="grin", pose="stand", at=(-3.2, 9.1), h=1.75, flip=True),
                    dict(role="x11", expr="shock", pose="arms_up", at=(1.7, 3.6), h=1.8, flip=True), dict(role="x12", expr="smirk", pose="hands_hips", at=(2.5, 8.7), h=1.75)]),
    # r2 (user: "it would be funny if they broke the scale"): the deck caves, the dial glass bursts, the needle wraps past the stop
    19: dict(set=MARKET, opt=dict(needle=2000.0, broken=True),
             cam=dict(loc=(3.4, 0.9, 2.95), at=(-2.84, 0.0, 2.95), lens=85, f=2.8, focus=(-2.84, 0.0, 2.95))),
    # "the businessman gets super excited": arms up, flinging bills, the broken scale and two fat cows behind him, the crowd cheering
    20: dict(set=MARKET, opt=dict(needle=2000.0, broken=True, money=[(-3.6, -3.4, 6, 6)]),
             cam=dict(loc=(-0.4, -5.6, 1.75), at=(-1.6, -2.2, 1.45), lens=42, f=2.8, focus=(-1.6, -2.2, 1.85)),
             cows=[dict(seed=0, at=(-0.9, 0.1, 0.05), yaw=200, action="Idle", frame=10, bloat=1.0), dict(seed=3, at=(1.2, -0.2, 0.0), yaw=170, action="Idle_2", frame=20, bloat=1.0)],
             cards=[dict(role="buyer", expr=dict(eo=1.0, ew=1.0, mouth="laugh", brow=0.16, brow_lift=0.12), pose="arms_up", at=(-1.6, -2.2), h=1.85),
                    dict(role="x13", expr="laugh", pose="arms_up", at=(-4.9, 2.3), h=1.8), dict(role="x14", expr="grin", pose="slap_knee", at=(-2.0, 4.4), h=1.75, flip=True),
                    dict(role="x15", expr="shock", pose="stand", at=(-6.1, 6.2), h=1.8)],
             fx=["flying_bills:-1.6,-2.2,1.6,0.9,0.6,1.1,70"]),
    # "gives him a ton of money": knee-deep in fat $ sacks and bricks of bills, bills raining down, the handshake
    21: dict(set=MARKET, opt=dict(needle=2000.0, broken=True, money=[(-1.6, -2.75, 14, 12), (-3.6, -1.6, 8, 6), (0.4, -1.8, 6, 4)]),
             cam=dict(loc=(-1.0, -6.4, 1.8), at=(-1.5, -2.2, 1.35), lens=35, f=2.8, focus=(-1.5, -2.2, 1.5)),
             cards=[dict(role="he", expr="grin", pose="shake_r", at=(-2.25, -2.2), h=1.85),
                    dict(role="buyer", expr="laugh", pose="shake_l", at=(-1.02, -2.25), h=1.85),
                    dict(role="x16", expr="laugh", pose="arms_up", at=(-4.3, 3.3), h=1.8), dict(role="x17", expr="grin", pose="laugh_point", at=(0.1, 4.8), h=1.75, flip=True),
                    dict(role="x18", expr="shock", pose="stand", at=(-2.8, 8.5), h=1.8)],
             fx=["flying_bills:-1.6,-2.4,1.7,1.3,0.7,1.2,90"]),
    # ---------------------------------------------------------------- S7 road
    # r2 ("and then they run out of there"): the fat herd gallops off down the road, the buyer whooping along behind, farm folk watching
    22: dict(set=ROAD, opt=dict(herd_n=50, herd_mode="gallop", herd_y0=6),
             cam=dict(loc=(-3.6, -2.2, 1.85), at=(-1.0, 12.0, 1.0), lens=24, f=8.0),
             cows=[dict(seed=1, at=(-0.8, 5.2), yaw=92, action="Gallop", frame=4, bloat=1.0), dict(seed=4, at=(1.4, 7.8), yaw=88, action="Gallop", frame=11, bloat=1.0)],
             cards=[dict(role="buyer", expr="laugh", pose="lead", at=(-2.7, 2.6), h=1.85),
                    dict(role="x30", expr="laugh", pose="arms_up", at=(5.6, 8.0), h=1.75, flip=True), dict(role="x31", expr="smirk", pose="hands_hips", at=(-6.0, 11.0), h=1.8),
                    dict(role="x32", expr="grin", pose="stand", at=(6.6, 16.0), h=1.75, flip=True)]),
    # ---------------------------------------------------------------- S9 inside a cow
    23: dict(set=BELLY, opt={},
             cam=dict(loc=(0.8, -5.2, 1.5), at=(0.1, -0.7, 0.95), lens=32, f=4.0, focus=(0.0, -0.75, 0.95))),
    24: dict(set=BELLY, opt={},
             cam=dict(loc=(0.85, -2.3, 1.62), at=(0.75, -0.98, 1.55), lens=50, f=2.8, focus=(0.75, -0.98, 1.55))),
    # ---------------------------------------------------------------- S6 again: HE with the money
    25: dict(set=MARKET, opt=dict(needle=2000.0, broken=True, money=[(-2.7, -0.9, 16, 14), (-1.0, -1.4, 6, 6)]),
             cam=dict(loc=(-2.0, -5.4, 1.8), at=(-2.4, -2.4, 1.5), lens=50, f=2.0, focus=(-2.4, -2.4, 1.8)),
             cards=[dict(role="he", expr="wink", pose="bite_coin", at=(-2.4, -2.4), h=1.85)]),
    # ---------------------------------------------------------------- S7 road: the tails, the flood
    26: dict(set=ROAD, opt=dict(herd_n=50, tails=1.0),
             cam=dict(loc=(0.6, -1.5, 1.3), at=(0.2, 30.0, 1.15), lens=24, f=8.0),
             cows=[dict(seed=k, at=(-1.6 + 1.6 * (k % 3), 3.2 + 1.9 * (k // 3)), yaw=90 + (k - 2) * 3, action="Walk", frame=6 + 5 * k, bloat=1.0, tail_up=1.0) for k in range(6)]),
    # r2 ("pee all of their weight out... smaller and skinnier... he needs to be washed away"): a torrent fills the road,
    # the cows are skinny again, the buyer is swept off his feet, his top hat sailing away
    27: dict(set=ROAD, opt=dict(herd_n=40, tails=1.0, flood=True, herd_y0=8.0, skinny=1.0),
             cam=dict(loc=(-1.4, 0.4, 2.0), at=(-2.6, 5.6, 1.3), lens=35, f=2.8, focus=(-2.6, 5.6, 1.3)),
             cows=[dict(seed=2, at=(0.6, 8.2), yaw=95, action="Walk", frame=10, skinny=1.0, tail_up=1.0, tongue=0.8)],
             cards=[dict(role="buyer", expr=dict(eo=1.0, ew=1.0, mouth="shout", brow=0.2, brow_lift=0.12), pose="arms_up", at=(-2.6, 5.6), h=1.85, roll=-34, z=0.35, nohat=True)],
             fx=["splash_at:-2.4,5.7,0.9", "flying_hat:-1.6,5.0,2.5"]),
    # ---------------------------------------------------------------- S8 the exchange, years later
    # r3 (user: "a normal 1980s trading floor... people screaming, papers everywhere, stocks plummeting... getting angry"):
    # HE in the suit strolls through a screaming, red-faced 1980s floor; the board behind explains WATERED STOCK
    28: dict(set=HALL, opt=dict(stack_swell=0.0),
             cam=dict(loc=(5.6, -7.4, 1.7), at=(1.4, -0.6, 2.35), lens=26, f=5.6, focus=(3.6, -4.2, 1.6)),   # r3c: in on the people, the post + boards above them
             cards=[dict(role="he_suit", expr="smirk", pose="stroll", at=(3.6, -4.2), h=1.85)] +
                   [dict(role="t%d" % (20 + k), expr=["rage", "panic", "rage", "shout", "rage", "panic"][k % 6], pose=["arms_up", "shout_paper", "stand", "arms_up", "shout_paper", "shake_r"][k % 6],
                         at=xy, h=1.72 + 0.05 * (k % 3), flip=bool(k % 2)) for k, xy in enumerate([(0.98, -3.24), (-1.16, -2.95), (-2.48, -2.06), (-3.8, -1.16), (-0.19, -2.24), (1.79, -2.64), (3.91, -2.95), (5.24, -1.98),
                                                                                                   (4.79, -0.45), (3.15, -1.65), (-1.36, -1.23), (0.78, -1.53), (2.4, -0.34), (5.69, -3.51), (-1.3, 0.85), (2.7, 0.95)])] +
                   [dict(role="t%d" % (60 + k), expr=["rage", "panic", "shout", "rage", "shock"][k % 5], pose=["arms_up", "shout_paper", "arms_up", "shout_paper", "stand"][k % 5],
                         at=(pc[0] + rr * math.cos(a), pc[1] + rr * math.sin(a)), z=zz, h=1.74, flip=bool(k % 2))
                    for k, (pc, rr, a, zz) in enumerate([((10.0, 6.4), 3.15, a_, 0.6) for a_ in (3.4, 3.9, 4.4, 5.3, 5.9)] + [((10.0, 6.4), 0.9, a_, 0.0) for a_ in (1.0, 3.6)] +
                                                        [((-10.0, 6.4), 3.15, a_, 0.6) for a_ in (5.6, 6.1, 0.2)] + [((-10.0, 6.4), 0.8, a_, 0.0) for a_ in (5.0,)])]),
    29: dict(set=HALL, opt=dict(stack_swell=0.55),
             cam=dict(loc=(4.3, -8.6, 1.8), at=(1.7, -4.6, 1.3), lens=35, f=2.8, focus=(1.6, -4.5, 1.0)),
             cards=[dict(role="he_suit", expr="sly", pose="pour", at=(2.45, -4.95), h=1.85)] +
                   [dict(role="t%d" % (40 + k), expr=["rage", "panic", "rage", "shout"][k], pose=["arms_up", "shout_paper", "shake_r", "arms_up"][k], at=xy, h=1.76, flip=bool(k % 2))
                    for k, xy in enumerate([(-0.95, -0.45), (1.0, -0.45), (-2.9, -0.45), (-4.85, -2.35)])]),
    30: dict(set=HALL, opt=dict(stack_swell=1.0, burst=True, burst_clear=(2.3, -7.0, 2.15, 1.6, -2.9, 1.55, 0.5)),
             cam=dict(loc=(2.3, -7.0, 2.15), at=(1.5, -3.6, 1.35), lens=50, f=2.0, focus=(1.5, -4.5, 1.0)),
             cards=[dict(role="he_suit", expr="smirk", pose="tip_hat", at=(1.6, -2.9), h=1.85)]),
}
