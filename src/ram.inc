; Hotwire Bay. All player/world positions are pixels. Player fractions are
; kept separately so a coordinate can span the full 8192 pixel map.
B_BUTTON = $8000
Y_BUTTON = $4000
SELECT   = $2000
START    = $1000
UP       = $0800
DOWN     = $0400
LEFT     = $0200
RIGHT    = $0100
A_BUTTON = $0080
X_BUTTON = $0040
L_BUTTON = $0020
R_BUTTON = $0010
CONFIRM  = START | A_BUTTON | B_BUTTON

TITLE   = 0
PLAY    = 1
BRIEF   = 2
PAUSE   = 3
ATLAS   = 4
WRECK   = 5
ENDING  = 6
JOBS    = 7
RESULT  = 8
WORKSHOP = 9

OAM     = $0800
OAM_HI  = $0a00
COLUMN  = $0a20
HUD     = $0c00
SAVE    = $306000

.segment "ZEROPAGE"
; The frame loop, input and screen state.
frame:      .res 2
pad:        .res 2
tap:        .res 2
state:      .res 2
menu:       .res 2
saved:      .res 2
; The web player reads these three words when translating title menu taps.
.assert state = 6 .and menu = 8 .and saved = 10, lderror, "Update web title input offsets"
freeRide:   .res 2
sceneTime:  .res 2
; Scratch for printing, pathfinding, and world streaming.
strPtr:     .res 2
ink:        .res 2
target:     .res 2
p0:         .res 4
p1:         .res 4
t0:         .res 2
t1:         .res 2
t2:         .res 2
t3:         .res 2
t4:         .res 2
t5:         .res 2
t6:         .res 2
t7:         .res 2

.segment "BSS"

.segment "ZEROPAGE"
px:         .res 2
py:         .res 2
fracX:      .res 2
fracY:      .res 2
velX:       .res 2
velY:       .res 2
speed:      .res 2
heading:    .res 2
wantDir:    .res 2
maxSpeed:   .res 2
radius:     .res 2
vehicle:    .res 2
paint:      .res 2
walking:    .res 2
health:     .res 2
nitro:      .res 2
boosting:   .res 2
invulnerable:.res 2
shake:      .res 2
heat:       .res 2
wanted:     .res 2
cash:       .res 2
nearNode:   .res 2
borough:    .res 2
probe:      .res 4
camX:       .res 2
camY:       .res 2
leftTile:   .res 2
topTile:    .res 2
oldLeft:    .res 2
oldTop:     .res 2
dirtyCol:   .res 2
dirtyRow:   .res 2
colVRAM:    .res 2
rowVRAM:    .res 2
rowAddr:    .res 4
page:       .res 2
carAddr:    .res 2
sx:         .res 2
sy:         .res 2
frontNext:  .res 2
smallNext:  .res 2
objCount:   .res 2
objAttr:    .res 2
objRadius:  .res 2

.segment "BSS"

.segment "ZEROPAGE"
random:     .res 2
pulse:      .res 2
reload:     .res 2
challenge:     .res 2
cool:       .res 2
policeNear: .res 2
score:      .res 2
smashes:    .res 2
busts:      .res 2
message:    .res 2
msgTime:    .res 2
sound:      .res 2
dx:         .res 2
dy:         .res 2
distX:      .res 2
distY:      .res 2
nodeX:      .res 2
nodeY:      .res 2
roadMask:   .res 2
routePtr:   .res 4
carStep:    .res 2
carIndex:   .res 2
staging:    .res 2
isCop:      .res 2
chosen:     .res 2
nearest:    .res 2
smashed:    .res 2

; Traffic. Array indices are word offsets, including the two reserved
; parked car slots. Police may be hijacked just like other vehicles.
CIV_END = 14
COP_END = 24
CAR_END = 28
LANE = 1
HUNT = 2
BURN = 3
PARKED = 4
WRECKED = 5
VACANT = 6                       ; parked cruiser with a foot patrol

.segment "BSS"
carMode:   .res CAR_END
carX:      .res CAR_END
carY:      .res CAR_END
carKind:   .res CAR_END
carColor:  .res CAR_END
carDir:    .res CAR_END
carGoal:   .res CAR_END
carTimer:  .res CAR_END
carSpeed:  .res CAR_END
carFrac:   .res CAR_END
carStun:   .res CAR_END

.segment "ZEROPAGE"
localPtr:   .res 4
localKind:  .res 2
localID:    .res 2
localHead:  .res 2
localX:     .res 2
localY:     .res 2
tapes:      .res 2
garageWait: .res 2
debrisX:    .res 2
debrisY:    .res 2
debrisTime: .res 2
radio:      .res 2
.segment "BSS"
tapeFlags: .res 54

BROKEN = $7e2000

.segment "ZEROPAGE"
stage:      .res 2
chapter:    .res 2
job:        .res 2
goal:       .res 2
goalX:      .res 2
goalY:      .res 2
stepCount:  .res 2
seconds:    .res 2
ticks:      .res 2
pin:        .res 2
navDir:     .res 2
navRange:   .res 2
navX:       .res 2
navY:       .res 2
hover:      .res 2
dpEnd:
; Reserved for display only. Reset defaults to controller labels. The web
; front end selects the alternative legends when its last input was a key.
keyHints:   .res 2
.assert keyHints = $fc, lderror, "Update web player hint offset"

.segment "BSS"
checkpointX:   .res 2
checkpointY:   .res 2
checkpointCar: .res 2
checkpointInk: .res 2
failCause:     .res 2
stopped:       .res 2
prevChapter:   .res 2
saveBuffer:    .res 80
routeGoal:     .res 2
routeFrom:     .res 2
chartRepeat:   .res 2
routeDots:     .res 2
dayClock:      .res 2
tone:          .res 2
flight:        .res 2
best:          .res 2
gate:          .res 2
recordSet:     .res 2
failed:        .res 2
returnClock:   .res 2
nearShop:      .res 2
brakeTime:     .res 2
model:         .res 2
swatch:        .res 2  ; indexed along with model in workshopTick
price:         .res 2
replacePrompt: .res 2
seeking:       .res 2
bodyX:         .res 2  ; half extents for the current heading
bodyY:         .res 2
lastX:         .res 2
lastY:         .res 2
carPushX:      .res CAR_END
carPushY:      .res CAR_END
hitAxis:       .res 2
hitSpeed:      .res 2
hitSign:       .res 2
hitOffset:     .res 2
; Four independent short, world-space knockdown animations.
FALL_END = 8
nextFall:      .res 2
fallTime:      .res FALL_END
fallX:         .res FALL_END
fallY:         .res FALL_END
fallDX:        .res FALL_END
fallDY:        .res FALL_END
fallLook:      .res FALL_END

; Arcade equipment is indexed in words. Remember separate selections in
; the car and on foot. Neither equipment nor live encounters go into SRAM.
PULSE_GEAR = 0
HANDGUN    = 2
SMG        = 4
RIFLE      = 6
ROCKET     = 8
PLAYER_END = CIV_END             ; seven player slots, then one per officer
SHOT_END   = COP_END
PULL_TIME  = 48
combatStart:
weapon:        .res 2
otherWeapon:   .res 2
fireWait:      .res 2
flash:         .res 2
aimTime:       .res 2
sparkTime:     .res 2
sparkX:        .res 2
sparkY:        .res 2
blastTime:     .res 2
blastX:        .res 2
blastY:        .res 2
liveShots:     .res 2
shotLeft:      .res 2
shotRight:     .res 2
shotTop:       .res 2
shotBottom:    .res 2
shotX:         .res SHOT_END
shotY:         .res SHOT_END
shotFracX:     .res SHOT_END
shotFracY:     .res SHOT_END
shotVX:        .res SHOT_END
shotVY:        .res SHOT_END
shotTime:      .res SHOT_END
shotType:      .res SHOT_END
shotAngle:     .res SHOT_END
carDamage:     .res CAR_END
; Officer arrays share the parent cruiser's word offset, even after theft.
officerHP:     .res COP_END
officerX:      .res COP_END
officerY:      .res COP_END
officerWait:   .res COP_END
officerFlash:  .res COP_END
officerGrab:   .res COP_END
officerPose:   .res COP_END
doorMeter:     .res 2
forcedExit:    .res 2
combatEnd:
; The route works in intersections. A story actor and the thing the
; navigator points at can both be anywhere between those intersections.
scenePage:      .res 2
sceneUpload:    .res 2
sceneTask:      .res 2             ; table index, independent of the story save
sceneStart:
hideGuide:      .res 2
focusX:         .res 2
focusY:         .res 2
spotX:          .res 2
spotY:          .res 2
actorX:         .res 2
actorY:         .res 2
actorFlip:      .res 2
actorPhase:     .res 2
actorTimer:     .res 2
actorStep:      .res 2
actorHP:        .res 2
actorFlash:     .res 2
walkX:          .res 2
walkY:          .res 2
sideX:          .res 2
sideY:          .res 2
doorSide:       .res 2
seatSide:       .res 2
escapeNode:     .res 2
runNode:        .res 2
missionCar:     .res 2
sceneResult:    .res 2
sceneCue:       .res 2
workMeter:      .res 2
sceneEnd:
bssEnd:
.assert bssEnd <= OAM, lderror, "Game variables overlap shadow OAM"
