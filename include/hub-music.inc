; Mother house BGM. CH1 and CH2 coexist with the chase audio because
; they are released before entering any other wing.
SECTION "Hub music playback", ROM0
HubMusicTick:
    ld a,[wMapRegion]
    and a
    jr nz,.notHub
    ld a,[wPaused]
    and a
    jr nz,.notHub
    ld a,[wState]
    and a ; ST_EXPLORE (including menus and the floor map)
    jr z,.hub
    cp ST_HIDE ; keep both voices running while hiding in the safe hub
    jr z,.hub
    cp ST_INTRO ; start on the first wake-up panel, not on the title
    jr nz,.notHub
.hub:
    ld a,1
    ld [wHubWanted],a
    ld a,[wHubHost]
    and a
    jr nz,StopHubNative
    ld a,[wHubNative]
    and a
    jr nz,.play
    inc a
    ld [wHubNative],a
    ld hl,HubLeadScore
    ld a,l
    ld [wHubLead+1],a
    ld a,h
    ld [wHubLead+2],a
    ld hl,HubBassScore
    ld a,l
    ld [wHubBass+1],a
    ld a,h
    ld [wHubBass+2],a
    xor a
    ld [wHubLead],a
    ld [wHubBass],a
    ldh [rAUD1SWEEP],a
    ld a,$40 ; melody: soft 25% pulse
    ldh [rAUD1LEN],a
    ld a,$80 ; accompaniment: fuller 50% pulse
    ldh [rAUD2LEN],a
.play:
    ld a,BANK(HubLeadScore)
    ld [MBC5_ROM_BANK_LO],a
    ld hl,wHubLead
    ld de,HubLeadScore
    ld bc,$6512 ; CH1: melody with gentle decay (NR12)
    call HubMusicVoice
    ld hl,wHubBass
    ld de,HubBassScore
    ld bc,$5417 ; CH2: audible accompaniment with quicker decay (NR22)
    call HubMusicVoice
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret
.notHub:
    xor a
    ld [wHubWanted],a
StopHubNative:
    ld a,[wHubNative]
    and a
    ret z
    xor a
    ld [wHubNative],a
    ldh [rAUD1ENV],a
    ldh [rAUD2ENV],a
    ret

; HL=timer/address, DE=loop start, B=envelope, C=audio register low byte.
HubMusicVoice:
    ld a,[hl]
    and a
    jr z,.next
    dec [hl]
    ret nz
.next:
    push hl
    inc hl
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,[hli]
    and a
    jr nz,.event
    ld h,d
    ld l,e
    ld a,[hli]
.event:
    pop de ; DE is the voice state pointer
    ld [de],a
    ld a,[hli]
    push af ; frequency low
    ld a,[hli]
    push af ; frequency high
    inc de
    ld a,l
    ld [de],a
    inc de
    ld a,h
    ld [de],a
    pop af
    ld d,a
    pop af
    ld e,a
    ld a,d
    cp $ff
    jr nz,.note
    xor a
    ldh [c],a
    ret
.note:
    ld a,b
    ldh [c],a
    inc c
    ld a,e
    ldh [c],a
    inc c
    ld a,d
    ldh [c],a
    ret

INCLUDE "hub_music_data.inc"
