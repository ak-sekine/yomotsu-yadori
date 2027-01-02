; Title, mother house, and ending BGM share CH1 and CH2.
; Mode 3: ending, mode 2: title, mode 1: mother house, mode 0: silent.
; The player and scores occupy the same switchable ROM bank. Keep only
; the entry/return shim fixed; preserve bank 1 for the rest of the loop.
SECTION "Hub music playback", ROM0
HubMusicTick:
    ld a,BANK(HubMusicTickBanked)
    ld [MBC5_ROM_BANK_LO],a
    call HubMusicTickBanked
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret

INCLUDE "hub_music_data.inc"
HubMusicTickBanked:
    ld a,[wState]
    cp ST_TITLE
    jr z,.title
    cp ST_CLEAR
    jr nz,.checkHub
    ld a,[wIntroPage]
    and a
    jp z,.notHub ; the blackout is silent
    ld a,[wHubNative]
    cp 3
    jr z,.ending
    ; Start only when the hospital view and caption reach the LCD.
    ld a,[wDirty]
    and a
    jp nz,.notHub
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    jp nz,.notHub
.ending:
    ld a,3
    jr .wanted
.checkHub:
    ld a,[wMapRegion]
    and a
    jp nz,.notHub
    ld a,[wPaused]
    and a
    jp nz,.notHub
    ld a,[wState]
    and a ; ST_EXPLORE (including menus and the floor map)
    jr z,.hub
    cp ST_HIDE ; keep both voices running while hiding in the safe hub
    jr z,.hub
    cp ST_INTRO ; switch to mother house on the first wake-up panel
    jp nz,.notHub
.hub:
    ld a,1
    jr .wanted
.title:
    ld a,2
.wanted:
    ld [wHubWanted],a
    ld b,a
    ld a,[wHubHost]
    and a
    jp nz,StopHubNative
    ld a,[wHubNative]
    cp b
    jr z,.play
    ld a,b
    ld [wHubNative],a
    ld hl,HubLeadScore
    ld de,HubBassScore
    cp 2
    jr z,.initTitle
    cp 3
    jr nz,.init
    ld hl,EndingLeadScore
    ld de,EndingBassScore
    jr .init
.initTitle:
    ld hl,TitleLeadScore
    ld de,TitleBassScore
.init:
    ld a,l
    ld [wHubLead+1],a
    ld a,h
    ld [wHubLead+2],a
    ld a,e
    ld [wHubBass+1],a
    ld a,d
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
    ld hl,wHubLead
    ld de,HubLeadScore
    ld bc,$6512 ; CH1: melody with gentle decay (NR12)
    ld a,[wHubNative]
    cp 2
    jr z,.titleLead
    cp 3
    jr nz,.lead
    ld de,EndingLeadScore
    ld b,$77
    jr .lead
.titleLead:
    ld de,TitleLeadScore
    ld b,$77
.lead:
    call HubMusicVoice
    ld hl,wHubBass
    ld de,HubBassScore
    ld bc,$5417 ; CH2: audible accompaniment with quicker decay (NR22)
    ld a,[wHubNative]
    cp 2
    jr z,.titleBass
    cp 3
    jr nz,.bass
    ld de,EndingBassScore
    ld b,$56
    jr .bass
.titleBass:
    ld de,TitleBassScore
    ld b,$65
.bass:
    jp HubMusicVoice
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

ASSERT BANK(HubLeadScore) == BANK(TitleLeadScore)
ASSERT BANK(HubLeadScore) == BANK(TitleBassScore)
ASSERT BANK(HubLeadScore) == BANK(EndingLeadScore)
ASSERT BANK(HubLeadScore) == BANK(EndingBassScore)
ASSERT BANK(HubLeadScore) == BANK(HubMusicTickBanked)
