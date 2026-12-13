.include "story.s"
.include "events.s"
.include "street.s"
.include "traffic.s"
.include "boarding.s"
.include "combat.s"
.include "patrol.s"
.include "missions.s"
.include "video.s"
.include "draw.s"
.include "drive.s"
.include "nav.s"
.include "interface.s"
.include "map.s"
.include "challenges.s"
.include "garage.s"

.a16
gameFrame:
    lda state
    cmp #PLAY
    jne modal
    lda tap
    bit #START
    jne openPause
    bit #SELECT
    jne mapOpen
    bit #L_BUTTON
    beq @run
    inc radio
    lda radio
    cmp #3
    bcc :+
    stz radio
:
    ldx radio
    lda #MSG_MUSIC0
    cpx #0
    beq :+
    txa
    clc
    adc #MSG_MUSIC1-1
:
    jsr notify
@run:
    inc dayClock
    stz smashed
    jsr updateHeat
    jsr useActions
    jsr movePlayer
    jsr combatTick
    jsr traffic
    jsr patrolTick
    jsr missionTick
    jsr stream
    jsr render
    jmp storyTick

render:
    jsr clearObjects
    jsr drawPlayer
    jsr drawMission
    jsr drawCombat
    jsr drawOfficers
    jsr drawEffects
    jsr navigate
    jsr drawTraffic
    jsr streetLife
    jsr pickups
    jmp dashboard
