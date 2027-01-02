INCLUDE "hardware.inc"
INCLUDE "input.inc"


DEF MBC5_RAM_ENABLE EQU $0000
DEF MBC5_ROM_BANK_LO EQU $2000
DEF MBC5_ROM_BANK_HI EQU $3000
DEF MBC5_RAM_BANK EQU $4000

DEF ST_EXPLORE EQU 0
DEF ST_CHASE EQU 2
DEF ST_HIDE EQU 3
DEF ST_INTRO EQU 4
DEF ST_CAUGHT EQU 5
DEF ST_CLEAR EQU 6
DEF ST_TITLE EQU 7
DEF MENU_COMMAND EQU 1
DEF MENU_EMPTY EQU 2
DEF MENU_HIDE_CLOSET EQU 3
DEF MENU_HOST EQU 4
DEF MENU_RITE EQU 5
DEF MENU_LAUNDRYNOTE EQU 6
DEF MENU_LAUNDRY EQU 7
DEF MENU_KITCHENNOTE EQU 8
DEF MENU_OIL EQU 9
DEF MENU_OLDNOTE EQU 10
DEF MENU_BOLT EQU 11
DEF MENU_LANTERN_CLOSED EQU 12
DEF MENU_BOTTLE EQU 13
DEF MENU_GUEST EQU 14
DEF MENU_LAUNDRY_GUEST EQU 15
DEF MENU_ROOM_COMMAND EQU 16
DEF MENU_ROOMNOTE EQU 17
DEF MENU_MATCHKEY EQU 18
DEF MENU_OILVALVE EQU 19
DEF MENU_LANTERNCHECK EQU 20
DEF MENU_FINALPREP EQU 21
DEF MENU_ITEM_NONE EQU 22
DEF MENU_ITEM_ALL EQU MENU_ITEM_NONE+7
DEF MENU_MATCHKEY_CLOSET EQU MENU_ITEM_ALL+1
DEF MENU_BOTTLE_CLOSET EQU MENU_ITEM_ALL+2
DEF MENU_LANTERNCHECK_CLOSET EQU MENU_ITEM_ALL+3
DEF MENU_FINALPREP_CLOSET EQU MENU_ITEM_ALL+4
DEF MENU_GUEST_CLOSET EQU MENU_ITEM_ALL+5
DEF MENU_ITEM_KEY EQU MENU_ITEM_ALL+6
DEF MENU_ITEM_SELECT EQU 36
DEF TOOL_CRYSTAL EQU 21
DEF TOOL_MAP EQU 22
DEF TOOL_BOTTLE_KEY EQU 23
DEF TOOL_COUNT EQU TOOL_BOTTLE_KEY
DEF BOX_KEY_BIT EQU 0
DEF BOX_OPEN_BIT EQU 4
DEF ITEM_MATCH EQU 1
DEF ITEM_OIL EQU 2
DEF ITEM_LANTERN EQU 4
DEF ITEM_COMPLETE EQU 7
DEF GHOST_PATROL EQU 1
DEF GHOST_TRACK EQU 2
DEF GHOST_LAST EQU 3
DEF GHOST_SEARCH EQU 4
DEF GHOST_LISTEN EQU 5
DEF GHOST_LISTEN_WAIT EQU 6
DEF NOISE_CHANCE_LIMIT EQU 25 ; 24 of the 255 nonzero LFSR states
DEF NOISE_NEAR_RANGE EQU 2 ; straight-line distance from player
DEF NOISE_LISTEN_WAIT_FRAMES EQU 78
DEF NOISE_NOTICE_FRAMES EQU 120
DEF GHOST_SIGHT EQU 5
DEF rDIV EQU $FF04
DEF START_PATROL_FRAMES EQU 150
DEF PATROL_STEP_FRAMES EQU 78
DEF CHASE_STEP_FRAMES EQU 24
DEF SPOTTED_WAIT_FRAMES EQU 120
DEF CAUGHT_WAIT_FRAMES EQU 90 ; one and a half seconds after the capture view is visible
DEF MOVE_MIN_FRAMES EQU 8 ; minimum spacing (~0.13 s), plus completion of the previous view
DEF STAMINA_MAX EQU 10
DEF STAMINA_REST_FRAMES EQU 72
DEF STAMINA_REGEN_FRAMES EQU 36
DEF STAMINA_HUD_WIDTH EQU 11

DEF DEMO_ROW_WIDTH EQU 20
DEF DEMO_VIEW_ROWS EQU 8
DEF DEMO_TEXT_ROWS EQU 10
DEF DEMO_VIEW_SIZE EQU DEMO_ROW_WIDTH * DEMO_VIEW_ROWS
DEF DEMO_TEXT_SIZE EQU DEMO_ROW_WIDTH * DEMO_TEXT_ROWS
DEF CRYSTAL_CLOSEST_FRAMES EQU 16
DEF HEARTBEAT_RANGE EQU 6
DEF CRYSTAL_X EQU DEMO_ROW_WIDTH*8-18
DEF CRYSTAL_Y EQU DEMO_VIEW_ROWS*8-18
DEF DEMO_CELL_COUNT EQU 104
DEF GHOST_SEARCH_CAPACITY EQU 16 ; generator asserts every candidate list fits
DEF HUB_START EQU 80
DEF HUB_HOST EQU 81
DEF FINAL_RITE EQU 98
DEF DEMO_DMG_LCD EQU LCDCF_ON | LCDCF_BGON

SECTION "Prototype WRAM", WRAM0
wLocation:: ds 1
wMapRegion:: ds 1 ; current chapter, IDs are chapter-local
wFacing:: ds 1
wState:: ds 1
wCaughtWait:: ds 1 ; count only after the capture image has reached the display
wIntroPage:: ds 1
wTitleMessage:: ds 1
wUseExistingSave:: ds 1
wHubLead:: ds 3
wHubBass:: ds 3
wSaveSlot:: ds 1
wSaveSeq:: ds 1
wPaused:: ds 1
wFloorOpen:: ds 1
wFloorRendering:: ds 1
wFloorWidth:: ds 1
wFloorHeight:: ds 1
wFloorLeft:: ds 1
wFloorTop:: ds 1
wFloorSpanX:: ds 1
wFloorScrollX:: ds 1
wFloorScrollY:: ds 1
wFloorPlayerX:: ds 1
wFloorPlayerY:: ds 1
wFloorX:: ds 1
wFloorY:: ds 1
wFloorName:: ds 1
wFloorOAM:: ds 20
wHint:: ds 2
wHintBank:: ds 1
wPuzzleBits:: ds 3
wPuzzleId:: ds 1
wPuzzleStep:: ds 1
wPuzzleTarget:: ds 1
wInventory:: ds 1 ; ritual item bits, including those found on the current trip
wReturned:: ds 1 ; items that have safely reached the hub
wMechanisms:: ds 1 ; box key, valve, prepared wick, final latch, box open, wick installed, weight set, raw wick
wBolt:: ds 1
wBottle:: ds 1
wSupplies:: ds 1 ; cloth, counterweight, round tag, cabinet key
wExchangeHeld:: ds 2 ; amenities in hand
wExchangeDone:: ds 2 ; successful one-time trades, preserved on retry
wExchangeRewards:: ds 1 ; physical apparatus tools in hand
wExchangeUnlocked:: ds 1 ; tools fitted / locks opened
wClosetKeys:: ds 1 ; optional closet keys currently held
wClosetOpened:: ds 1 ; first four refuges low nibble; second four high
wProgressEnd::
DEF SAVE_PROGRESS_SIZE EQU wProgressEnd-wPuzzleBits
DEF SAVE_POSE_SIZE EQU 3
DEF SAVE_PAYLOAD_SIZE EQU SAVE_POSE_SIZE+SAVE_PROGRESS_SIZE
DEF SAVE_SLOT_SIZE EQU $40
; Bump only for incompatible diary progress changes; see README.md.
DEF SAVE_VERSION EQU 1
ASSERT SAVE_VERSION > 0 && SAVE_VERSION <= 255
ASSERT 5+SAVE_PAYLOAD_SIZE <= SAVE_SLOT_SIZE
wUseTool:: ds 1 ; selected tool id, or 0 when inspecting
wToolCursor:: ds 1
wPuzzleTool:: ds 1 ; restore item targeting if an apparatus sub-menu is cancelled
wPuzzleMenuId:: ds 1 ; previewed apparatus, not committed progress
wToolCount:: ds 1
wToolList:: ds TOOL_COUNT
wGhostCount:: ds 1
wGhostActive::
wEnemy:: ds 1
wTimer:: ds 1
wGhostMode:: ds 1
wGhostFacing:: ds 1
wGhostGoal:: ds 1
wGhostRng:: ds 1
wGhostSearchCount:: ds 1
wGhostSearch:: ds GHOST_SEARCH_CAPACITY ; swap-remove candidates, no repeated checks
wGhostWarn:: ds 1
wGhostActiveEnd::
DEF GHOST_RECORD_SIZE EQU wGhostActiveEnd-wGhostActive
wGhostSecond::
wEnemy2:: ds 1
wTimer2:: ds 1
wGhostMode2:: ds 1
wGhostFacing2:: ds 1
wGhostGoal2:: ds 1
wGhostRng2:: ds 1
wGhostSearchCount2:: ds 1
wGhostSearch2:: ds GHOST_SEARCH_CAPACITY
wGhostWarn2:: ds 1
ASSERT @-wGhostSecond == GHOST_RECORD_SIZE
wHasCrystal:: ds 1
wCrystalFrame:: ds 1 ; elapsed frames within the current half-cycle
wCrystalHalf:: ds 1 ; frames per light/dark state, or zero outside range
wCrystalDim:: ds 1
wCrystalFrame2:: ds 1 ; independent phase for second ghost
wCrystalHalf2:: ds 1
wCrystalDim2:: ds 1
wCrystalNearest:: ds 1 ; minimum squared distance, only for heartbeat
wCrystalAllMask:: ds 1 ; draw scratch
wCrystalBrightMask:: ds 1 ; union of bright quadrants
wCrystalPulseDirty:: ds 1 ; a phase changed after the last composition
wCrystalOAMDirty:: ds 1 ; four prepared tiles waiting for VBlank
wHeartbeatFrame:: ds 1 ; 0 = off; otherwise elapsed frames plus one
wHeartSoundNext:: ds 2
wHeartSoundFrames:: ds 1 ; nonzero while heartbeat owns CH4
wCrystalSprites:: ds 4 ; pending tile indices, 0 means hidden
wSpiritDepth:: ds 1 ; pending OAM pose: 1 + (distance-1)*4 + relative facing
wSpiritActive:: ds 1 ; current OAM pose (0 hidden)
wActionNoise:: ds 1
wCreakReady:: ds 1 ; one examined board; cleared on the next changed pose or other command
wNoiseNotice:: ds 1 ; frames remaining for the hearing notification
wMoveSoundFrames:: ds 1
wMoveSoundNext:: ds 2
wMoveSoundPending:: ds 1 ; cue waiting for heartbeat to finish
wMoveDelay:: ds 1
wMoveQueued:: ds 1 ; first pending directional edge only
wStamina:: ds 1
wStaminaWait:: ds 1
wViewActive:: ds 2
wViewPending:: ds 2
wPopupFlag:: ds 1
wPopupOutside:: ds 1
wPopupBank:: ds 1
wPopupSource:: ds 2
wTotalArtCount:: ds 1
wUploadBank:: ds 1
wUploadLeft:: ds 1 ; number of private art tiles
wUploadSource:: ds 2
wDecodeSource:: ds 2
wDecodeDest:: ds 2
wDecodeBudget:: ds 1
wDecodeDone:: ds 1
wDecodedTiles:: ds 1
wUploadedTiles:: ds 1
wUploadDest:: ds 2
wShowArrival:: ds 1
wMenu:: ds 1
wRoomSubject:: ds 1
wCursor:: ds 1
wCommand:: ds 1
wDirty:: ds 1
wBgSelect:: ds 1
wImageTileMode:: ds 1
wDrawRow:: ds 1
wImage:: ds DEMO_ROW_WIDTH * (DEMO_VIEW_ROWS + DEMO_TEXT_ROWS)
wHintWait:: ds 1 ; bit 7 waiting for draw, low bits visible frames
wHintReturnMenu:: ds 1 ; 0 commands, $ff normal view, otherwise explicit menu

SECTION "Runtime projection scratch", WRAM0
wRuntimeMap:: ds 160
wRuntimeSeen:: ds 256
wRuntimeTileHash:: ds 256
; Pending cell/edge jobs: local cell, camera-relative geometry, lo, hi, edge.
wCellJobs:: ds 5*32
wCellSpans:: ds 3*32 ; exclusive ending column, face ID, material
wCellJobCount:: ds 1
wCellSpanCount:: ds 1
wCellJob::
wCellJobLocal:: ds 1
wCellJobGeo:: ds 1
wCellJobLo:: ds 1
wCellJobHi:: ds 1
wCellJobEdge:: ds 1
wCellCutLeft:: ds 1
wCellCutRight:: ds 1
wCellPushEdge:: ds 1
wCellHashLo:: ds 1
wCellHashHi:: ds 1
wCellHashRemaining:: ds 1
wCellHashEnd:: ds 1
wRuntimeCount:: ds 1
wLoopPhase:: ds 1
wGameTickSerial:: ds 1
wRuntimePending:: ds 1
wRuntimeOrigin:: ds 1
wRuntimeFacing:: ds 1
wRuntimeRegion:: ds 1
wRuntimeLastLY:: ds 1
wRuntimeError:: ds 1
wRuntimeAxis:: ds 1
wRuntimeGroup:: ds 1
wRuntimeRow:: ds 1
wRuntimeGroupBank:: ds 1
wRuntimeHash:: ds 3

; Optional Web audio handshake. The ROM uses its normal APU without a host.
SECTION "Web heartbeat mailbox", WRAM0[$c700]
wHeartHostMagic:: ds 1
wHeartHostEnabled:: ds 1
wHeartHostSerial:: ds 1
wHeartHostCue:: ds 1 ; 0 = stop, 1 and 2 = the two recorded sounds
wCaughtHostEnabled:: ds 1
wCaughtHostSerial:: ds 1
wCaughtHostActive:: ds 1
wHubHost:: ds 1
wHubWanted:: ds 1
wHubNative:: ds 1

; Decode outside VBlank into a 2 KiB staging buffer. The map uses
; WRAMX; this buffer and the Web audio mailbox remain independent.
SECTION "Decoded private view tiles", WRAM0[$c800]
wDecodedArt:: ds 2048

; Read by Web from the same ROM it is about to run. Keep this address
; stable so that old Web wrappers cannot mistake a new save format.
SECTION "Diary compatibility metadata", ROM0[$0068]
    db "YDSV", SAVE_VERSION

SECTION "ROM Header", ROM0[$0100]
    nop
    jp Main
    ds $0150 - @, 0

SECTION "Prototype", ROM0[$0150]
Main:
    di
    ld sp, $DFFF
    xor a
    ld [MBC5_RAM_ENABLE], a
    ld [MBC5_ROM_BANK_HI], a
    ld [MBC5_RAM_BANK], a
    inc a
    ld [MBC5_ROM_BANK_LO], a
    ldh a, [rLCDC]
    bit 7, a
    jr z, .lcdOff
    call WaitVBlank
.lcdOff:
    xor a
    ldh [rLCDC], a
    ldh [rSCX], a
    ldh [rSCY], a
    ld [wBgSelect], a
    ld hl,OAM_BASE
    ld b,OAM_SIZE
.clearOAM:
    ld [hli],a
    dec b
    jr nz,.clearOAM
    ld hl,CrystalSpritePositions
    ld de,OAM_BASE
    ld bc,16
    call CopyRAM
    ld a,%11100100
    ldh [rOBP0],a
    ld a,$d0 ; transparent, pale face, midtone, dark outline
    ldh [rOBP1],a
    xor a
    ld [wSpiritActive],a
    ld a, LCDCF_BG8000
    ld [wImageTileMode],a
    call Input_Init
    call ResetPrologue
    xor a
    ld [wUseExistingSave],a
    ld [wTitleMessage],a
    ld a,ST_TITLE
    ld [wState],a
    call SoundInit
    ld a,BANK(DemoCommon)
    ld [MBC5_ROM_BANK_LO],a
    ld hl, DemoCommon
    ld de, $8800
    ld bc, DemoCommonEnd-DemoCommon
    call CopyRAM
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ld a, $ff
    ld [wViewActive], a
    ld [wViewActive+1], a
    call BuildImage
.bootArt:
    call DecodeArtChunk
    call UploadArt
    ld a, [wUploadLeft]
    and a
    jr nz, .bootArt
    ld a, [wViewPending]
    ld [wViewActive], a
    ld a,[wViewPending+1]
    ld [wViewActive+1],a
    ld a, DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld b, a
    ld de, $9800
    ld hl, wImage
    call CopyRows
    ld a, DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld [wDrawRow], a
    ld a, %11100100
    ldh [rBGP], a
    ld a, [wImageTileMode]
    or DEMO_DMG_LCD
    ldh [rLCDC], a
.loop:
    xor a
    ld [wLoopPhase],a
    call WaitVBlank
    ld a,1
    ld [wLoopPhase],a
    ld hl,wGameTickSerial
    inc [hl]
    ; Latch buttons at the beginning of VBlank rather than after the
    ; tile upload: short presses are otherwise missed during 3D rendering.
    call Input_Update
    ; Never start a full tile transfer late enough to run into the visible period.
    ldh a,[rLY]
    cp 145
    call c,DrawStep
    call MoveSoundTick
    call UpdateDemo
    call HubMusicTick
    call RuntimeTick
    call DecodeArtChunk
    ; Do not replace a back buffer currently being streamed to VRAM.
    ld a, [wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    jr nz, .loop
    ld a, [wDirty]
    and a
    call nz, BuildImage
    jr .loop

ResetPrologue:
    ld a,HUB_START
    ld [wLocation],a
    xor a
    ld [wMapRegion],a
    call LoadActiveMap
    call RoomExitDirection
    xor 2
    ld [wFacing],a
    xor a
    ld [wIntroPage], a
    ld [wCaughtWait],a
    ld [wNoiseNotice],a
    ld [wHasCrystal],a
    ld [wCrystalFrame],a
    ld [wCrystalHalf],a
    ld [wCrystalDim],a
    ld [wCrystalFrame2],a
    ld [wCrystalHalf2],a
    ld [wCrystalDim2],a
    ld [wCrystalPulseDirty],a
    ld [wCrystalOAMDirty],a
    ld [wHeartbeatFrame],a
    ld [wPaused], a
    ld [wFloorOpen],a
    ld [wTimer], a
    ld [wHint], a
    ld [wHint+1], a
    ld [wHintWait],a
    ld [wHintReturnMenu],a
    ld [wMoveDelay],a
    ld [wMoveQueued],a
    ld [wShowArrival], a
    ld [wMenu], a
    ld [wRoomSubject],a
    ld [wInventory], a
    ld [wReturned],a
    ld [wMechanisms],a
    ld [wPuzzleBits],a
    ld [wPuzzleBits+1],a
    ld [wPuzzleBits+2],a
    ld [wPuzzleStep],a
    ld [wPuzzleId],a
    ld [wPuzzleTarget],a
    ld [wPuzzleTool],a
    ld [wCursor],a
    ld [wCommand],a
    ld [wBolt], a
    ld [wBottle], a
    ld [wSupplies],a
    ld [wExchangeHeld],a
    ld [wExchangeHeld+1],a
    ld [wExchangeDone],a
    ld [wExchangeDone+1],a
    ld [wExchangeRewards],a
    ld [wExchangeUnlocked],a
    ld [wClosetKeys],a
    ld [wClosetOpened],a
    ld [wUseTool],a
    ld [wGhostMode], a
    ld [wGhostCount],a
    ld [wGhostMode2],a
    inc a ; keep the sound roll seeded before the first stage spawn
    ld [wGhostRng],a
    ld a, ST_INTRO
    ld [wState], a
    jp Refresh

Refresh:
    ; While the map is up, simulation changes do not redraw its static art.
    ld a,[wFloorOpen]
    and a
    ret nz
RefreshFloor:
    ld a, 1
    ld [wDirty], a
    ret

; Wait for a new VBlank edge so the game loop runs exactly once per frame.
WaitVBlank:
.waitVisible:
    ldh a, [rLY]
    cp 144
    jr nc, .waitVisible
.waitVBlank:
    ldh a, [rLY]
    cp 144
    jr c, .waitVBlank
    ret

UpdateDemo:
    ld a,[wState]
    cp ST_TITLE
    jp z,TitleInput
    cp ST_CAUGHT
    jp z,CaughtInput ; even START/SELECT must not interrupt the capture cue
    cp ST_CLEAR
    jp z,AdvanceEnding ; the epilogue is modal, not exploration
    ld a,[wFloorOpen]
    and a
    jp nz,FloorInput
    ld a, [wJoyPressed]
    and PAD_START
    jr z, .noPause
    ld a, [wPaused]
    xor 1
    ld [wPaused], a
    xor a
    ld [wMoveQueued],a
    call ClearPreparedFloor
    call StopCaughtSound
    call StopMoveSound
    call ResetHeartbeatRange
    jp Refresh
.noPause:
    ld a, [wPaused]
    and a
    ret nz
    ld a, [wState]
    cp ST_INTRO
    jp z, AdvanceIntro
    jr nc,.noFloor
    ld a,[wJoyPressed]
    and PAD_SELECT
    jp nz,OpenFloor
    ld a,[wState]
.noFloor:
    cp ST_HIDE
    jr z, .hidden
    xor a
    ld [wActionNoise],a
    call RecoverStamina
    ld a, [wMenu]
    and a
    jr z, .navigate
    xor a
    ld [wMoveQueued],a
    call MenuInput
    jr .tick
.navigate:
    call Navigation
.tick:
    ld a,[wState]
    cp ST_CLEAR
    jp z,ResetHeartbeatRange
    jr TickWorld
.hidden:
    xor a
    ld [wActionNoise],a
    call RecoverStamina
    call HiddenInput
    jr .tick
CaughtInput:
    ; Count the lockout from the VBlank that actually commits the
    ; capture image, not from the contact while its tiles are uploading.
    ld a,[wDirty]
    and a
    ret nz
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    ld hl,wCaughtWait
    ld a,[hl]
    and a
    jr z,.ready
    ld a,[wViewActive]
    cp LOW(DEMO_CAPTURE_VIEW)
    ret nz
    ld a,[wViewActive+1]
    cp HIGH(DEMO_CAPTURE_VIEW)
    ret nz
    dec [hl]
    ret nz
    jp Refresh ; reveal the A-button instruction, then wait for the swap
.ready:
    ; A fresh edge only, after the prompt has reached VRAM. Buttons
    ; pressed or held while locked are consumed by Input_Update normally.
    ld a,[wJoyPressed]
    and PAD_A
    jp nz,RetryStage
    ret

TickWorld:
    ld hl,wNoiseNotice
    ld a,[hl]
    and a
    jr z,.ghosts
    ; A previous action's notice must not carry into a new menu and
    ; appear to be a fresh sound. This only dismisses the notification:
    ; the ghosts keep their goals, warning timers and investigation.
    ld a,[wMenu]
    and a
    jr z,.countNotice
    ld [hl],1
.countNotice:
    dec [hl]
    call z,Refresh
.ghosts:
    call GhostTickAll
    jp CrystalTick

OpenFloor:
    xor a
    ld [wMoveQueued],a
    call ClearPreparedFloor
    ld a,1
    ld [wFloorOpen],a
    ld a,BANK(FloorInit)
    ld [MBC5_ROM_BANK_LO],a
    call FloorInit
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    call RefreshFloor
    jr FloorTick

FloorInput:
    call FloorControls
FloorTick:
    xor a
    ld [wActionNoise],a
    call RecoverStamina
    jp TickWorld

FloorControls:
    ld a,[wJoyPressed]
    ld b,a
    and PAD_SELECT|PAD_B
    jr z,.move
    xor a
    ld [wFloorOpen],a
    jp Refresh
.move:
    ld hl,wFloorX
    ld a,[wFloorWidth]
    bit 0,b
    jr nz,.plus
    bit 1,b
    jr nz,.minus
    inc hl
    ld a,[wFloorHeight]
    bit 3,b
    jr nz,.plus
    bit 2,b
    ret z
.minus:
    ld a,[hl]
    and a
    ret z
    dec [hl]
    jp RefreshFloor
.plus:
    dec a
    cp [hl]
    ret z
    inc [hl]
    jp RefreshFloor

AdvanceIntro:
    ld a, [wJoyPressed]
    and PAD_A|PAD_B
    ret z
    ld hl, wIntroPage
    inc [hl]
    ld a, [hl]
    cp INTRO_PAGE_COUNT
    jr nc, BeginExplore
    jp Refresh

BeginExplore:
    ld a,1
    ld [wHasCrystal],a
    ld a,HUB_START
    jp SpawnSafe
RetryStage:
    call StopCaughtSound
    ld a,[wUseExistingSave]
    and a
    jr z,.restart
    call RestoreDiary
    jp c,Refresh
.restart:
    xor a
    ld [wUseExistingSave],a
    jp ResetPrologue

TitleInput:
    ld a,[wJoyPressed]
    ld b,a
    and PAD_UP|PAD_DOWN
    jr z,.confirm
    ld a,[wCursor]
    xor 1
    ld [wCursor],a
    xor a
    ld [wTitleMessage],a
    jp Refresh
.confirm:
    ld a,b
    and PAD_A|PAD_START
    ret z
    ld a,[wCursor]
    and a
    jr z,.newGame
    call RestoreDiary
    jp c,Refresh
    ld a,1
    ld [wTitleMessage],a
    jp Refresh
.newGame:
    xor a
    ld [wUseExistingSave],a
    jp ResetPrologue

InspectDiary:
    ld a,MENU_DIARY
    ld [wMenu],a
    xor a
    ld [wCursor],a
    jp Refresh
CancelDiary:
    xor a
    ld [wRoomSubject],a
    ld [wHint],a
    ld [wHint+1],a
    jp Refresh

; Two alternating records in MBC5 RAM bank zero. A record is committed by
; writing its first byte last. If a write is interrupted, use the other
; slot. Version and checksum prevent loading uninitialized/partial data.
EnableDiaryRAM:
    xor a
    ld [MBC5_RAM_BANK],a
    ld a,$0a
    ld [MBC5_RAM_ENABLE],a
    ret

DiaryAddress:
    ; A is 0 or 1.
    and 1
    jr z,.first
    ld hl,$a000+SAVE_SLOT_SIZE
    ret
.first:
    ld hl,$a000
    ret

FindDiary:
    ld a,$ff
    ld [wSaveSlot],a
    xor a
    ld [wSaveSeq],a
    ld c,0
    call .consider
    ld c,1
.consider:
    ld a,c
    call DiaryAddress
    ld a,[hli]
    cp $59
    ret nz
    ld a,[hli]
    cp $44
    ret nz
    ld a,[hli]
    cp SAVE_VERSION
    ret nz
    ld a,[hli]
    ld e,a ; sequence, included in checksum
    ld b,SAVE_PAYLOAD_SIZE
.sum:
    xor [hl]
    inc hl
    dec b
    jr nz,.sum
    cp [hl]
    ret nz
    ld a,[wSaveSlot]
    cp $ff
    jr z,.take
    ld a,[wSaveSeq]
    ld b,a
    ld a,e
    sub b
    ret z
    bit 7,a
    ret nz ; sequence order wraps from 255 to 0
.take:
    ld a,e
    ld [wSaveSeq],a
    ld a,c
    ld [wSaveSlot],a
    ret

SaveDiary:
    call EnableDiaryRAM
    call FindDiary
    ld a,[wSaveSlot]
    xor 1
    call DiaryAddress
    push hl
    xor a
    ld [hli],a
    ld a,$44
    ld [hli],a
    ld a,SAVE_VERSION
    ld [hli],a
    ld a,[wSaveSeq]
    inc a
    ld [hli],a
    ld b,a
    ld a,[wFacing]
    ld [hli],a
    xor b
    ld b,a
    ld a,[wStamina]
    ld [hli],a
    xor b
    ld b,a
    ld a,[wStaminaWait]
    ld [hli],a
    xor b
    ld de,wPuzzleBits
    ld b,SAVE_PROGRESS_SIZE
.progress:
    ld c,a
    ld a,[de]
    inc de
    ld [hli],a
    xor c
    dec b
    jr nz,.progress
    ld [hl],a
    pop hl
    ld [hl],$59
    xor a
    ld [MBC5_RAM_ENABLE],a
    inc a
    ld [wUseExistingSave],a
    jp HintDiarySaved

RestoreDiary:
    call EnableDiaryRAM
    call FindDiary
    ld a,[wSaveSlot]
    cp $ff
    jr z,.missing
    call ResetPrologue
    call ResetZone
    ld a,[wSaveSlot]
    call DiaryAddress
    ld de,4
    add hl,de
    ld a,[hli]
    and 3
    ld [wFacing],a
    ld a,[hli]
    ld [wStamina],a
    ld a,[hli]
    ld [wStaminaWait],a
    ld de,wPuzzleBits
    ld bc,SAVE_PROGRESS_SIZE
    call CopyRAM
    xor a
    ld [MBC5_RAM_ENABLE],a
    ld a,[wClosetOpened]
    ld b,a
    swap a
    xor b
    and $0f
    ld hl,wClosetKeys
    or [hl]
    ld [hl],a
    ld a,1
    ld [wHasCrystal],a
    ld [wUseExistingSave],a
    scf
    ret
.missing:
    xor a
    ld [MBC5_RAM_ENABLE],a
    ret

SpawnSafe:
    ld [wLocation],a
    xor a
    ld [wMapRegion],a
    call LoadActiveMap
    xor a
    ld [wMenu],a
    ld [wHint],a
    ld [wHint+1],a
    call ResetZone
    call RoomExitDirection
    xor 2
    ld [wFacing],a
    jp Refresh

; Called only when changing maps. Nothing follows the player through a
; threshold: reset state, then start the patrol in the destination map.
ResetZone:
    call ResetHeartbeatRange
    xor a
    ld [wCreakReady],a
    ld [wRoomSubject],a
    ld [wState],a
    ld [wGhostWarn],a
    ld [wNoiseNotice],a
    ld [wGhostMode],a
    ld [wGhostMode2],a
    ld [wGhostCount],a
    ld [wGhostWarn2],a
    ld [wStaminaWait],a
    ld [wCrystalFrame],a
    ld [wCrystalHalf],a
    ld [wCrystalDim],a
    ld [wCrystalFrame2],a
    ld [wCrystalHalf2],a
    ld [wCrystalDim2],a
    ld [wCrystalPulseDirty],a
    ld [wCrystalOAMDirty],a
    ld a,STAMINA_MAX
    ld [wStamina],a
    ld a,1
    ld [wShowArrival],a
    ld a,[wMapRegion]
    and a
    ret z ; no ghost in the hub
    push af ; region
    ld a,1
    ld [wGhostCount],a
    pop af
    ld hl,DemoSpawns
    call OffsetHL
    ld a,[hl]
    ld [wEnemy],a
    ldh a,[rDIV]
    and a
    jr nz,.seed
    inc a
.seed:
    ld [wGhostRng],a
    and 3
    ld [wGhostFacing],a
    ld a,START_PATROL_FRAMES
    ld [wTimer],a
    jp NewPatrolGoal

; A=region, HL=ROM0 bank table, DE=ROM0 address table.
; Select banked regional table and return its base in HL.
SelectMapTable:
    push af
    call OffsetHL
    ld a,[hl]
    ld [MBC5_ROM_BANK_LO],a
    pop af
    add a
    ld h,d
    ld l,e
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ret

LoadActiveMap:
    ld a,[wMapRegion]
    ld hl,MapBankTable
    ld de,MapAddressTable
    call SelectMapTable
    ld de,MapOverlay
    ld bc,MapOverlayEnd-MapOverlay
    call CopyRAM
    ld de,MapWallKinds
    ld bc,DEMO_WALL_KIND_BYTES
    call CopyRAM
    ld a,$ff
    ld [wRouteRegion0],a
    ld [wRouteRegion1],a
    xor a
    ld [wRouteReplace],a
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret

UseGate:
    add a
    add a
    ld hl,DemoGateRecords
    call OffsetHL
    ld a,[hli]
    ld b,a
    ld a,[hli]
    ld c,a
    ld a,[wReturned]
    and [hl]
    cp [hl]
    jr z,.cross
    ld a,[hl]
    ld hl,DemoTextOilGateLocked
    cp ITEM_MATCH | ITEM_OIL
    jp z,ShowMoveHint
    ld hl,DemoTextGateLocked
    cp ITEM_COMPLETE
    jp nz,ShowMoveHint
    ld hl,DemoTextFinalLocked
    jp ShowMoveHint
.cross:
    ld a,[wStamina]
    and a
    jp z,Navigation.exhausted
    ld a,b
    ld [wLocation],a
    ld a,c
    ld [wFacing],a
    inc hl ; prerequisite byte is followed by destination region
    ld a,[hl]
    ld [wMapRegion],a
    call LoadActiveMap
    xor a
    ld [wHint],a
    ld [wHint+1],a
    call ResetZone
    ld a,2 ; the connecting doors are wooden
    call PlayMoveSound
    ; Bringing relics to the hub unlocks the next wing silently.
    ld a,[wMapRegion]
    and a
    jp nz,Refresh
    ld a,[wInventory]
    ld [wReturned],a
    jp Refresh

; Returns the heading of the room's only doorway, or $ff in a corridor.
RoomExitDirection:
    ld a,[wLocation]
    ld hl,MapRoomExits
    call OffsetHL
    ld a,[hl]
    cp $ff
    ret

Navigation:
    ld a, [wJoyPressed]
    ld b, a
    ; Results are modal for directional input, not for the world.
    ; Discard queued movement and accept only a fresh A/B edge after
    ; the result has reached VRAM and had a short readable grace.
    ld a,[wHint]
    ld c,a
    ld a,[wHint+1]
    or c
    jr z,.ready
    xor a
    ld [wMoveQueued],a
    ld hl,wHintWait
    ld a,[hl]
    and a
    jp z,.action
    bit 7,a
    jr z,.count
    ld a,[wDirty]
    and a
    ret nz
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    res 7,[hl]
.count:
    dec [hl]
    ret
.ready:
    xor a
    ld [wHintReturnMenu],a ; no pending result, discard any cancelled continuation
    ; D-pad edges are accepted only after the previous view reaches VRAM.
    ; Keep at most the first next edge; a menu action discards stale input.
    ld hl,wMoveDelay
    ld a,[hl]
    and a
    jr z,.delayDone
    dec [hl]
.delayDone:
    ld a,b
    and $0f
    jr nz,.queue
    ld a,b
    and PAD_A|PAD_B
    jr z,.tryQueued
    xor a
    ld [wMoveQueued],a
    jp .action
.queue:
    ld hl,wMoveQueued
    ld a,[hl]
    and a
    jr nz,.tryQueued
    ld a,b
    and $0f
    ld [hl],a
.tryQueued:
    ld a,[wMoveQueued]
    and a
    ret z
    ld a,[wMoveDelay]
    and a
    ret nz
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    ld a,[wRuntimePending]
    and a
    ret nz
    ld a,[wMoveQueued]
    ld b,a
    xor a
    ld [wMoveQueued],a
    ld a,MOVE_MIN_FRAMES
    ld [wMoveDelay],a
    bit 1, b ; left
    jr z, .notLeft
    ld a, [wFacing]
    dec a
    jr .turn
.notLeft:
    bit 0, b ; right
    jr z, .notRight
    ld a, [wFacing]
    inc a
.turn:
    and 3
    ld [wFacing], a
    jp .changed
.notRight:
    bit 3, b ; down turns around, even in a room
    jr z,.notBack
    ld a,[wFacing]
    xor 2
    jr .turn
.notBack:
    bit 2,b ; in a room, only the doorway leads anywhere
    jr z,.action
    call RoomExitDirection
    jr z,.forward
    ld b,a
    ld a,[wFacing]
    cp b
    ret nz
    xor a
    ld [wRoomSubject],a
.forward:
    call PoseIndex
    push hl
    ld de,MapGateIndex
    add hl,de
    ld a,[hl]
    pop hl
    cp $ff
    jp nz,UseGate
    ld de,MapNeighbors
    add hl,de
    ld a,[hl]
    cp $ff
    ret z
    ld b,a
    ld a,[wMapRegion]
    cp 4
    jr nz,.enter
    ld a,b
    cp FINAL_RITE
    jr nz,.enter
    ld a,[wMechanisms]
    bit 3,a
    jr nz,.enter
    ld hl,DemoTextNeedFinalPrep
    jp ShowMoveHint
.enter:
    ld hl,wStamina
    ld a,[hl]
    and a
    jp z,.exhausted
    ld a,b
    call LockedRefugeMask
    jp nz,MoveRefugeLocked
    dec [hl]
    ld a,STAMINA_REST_FRAMES
    ld [wStaminaWait],a
    push bc
    call PlayTraversalSound
    pop bc
    ld a,b
    ld [wLocation], a
    xor a
    ld [wRoomSubject],a
    ld a, 1
    ld [wShowArrival], a
.changed:
    xor a
    ld [wCreakReady],a
    ld [wHintWait],a
    ld [wRoomSubject],a
    ld [wHint], a
    ld [wHint+1], a
    jp Refresh
.action:
    bit 4,b ; A advances a discovery message or opens the menu.
    jr nz,.advance
    bit 5,b ; B advances a message, but does not open an idle menu.
    ret z
    ld a,[wHint]
    ld c,a
    ld a,[wHint+1]
    or c
    ret z
.advance:
    ; A/B acknowledges the inspected floor without opening commands.
    ; Its one safe step remains armed until actual movement or a new
    ; command, rather than being consumed by reading the result.
    ld a,[wCreakReady]
    and a
    jr z,.otherHint
    ld a,[wHint]
    ld c,a
    ld a,[wHint+1]
    or c
    jr z,.otherHint
.dismiss:
    xor a
    ld [wHintReturnMenu],a
    ld [wHintWait],a
    ld [wHint],a
    ld [wHint+1],a
    inc a
    ld [wShowArrival],a
    jp Refresh
.otherHint:
    ; The reference map is a second page of the shelf inspection.
    ; Check the current bank and address instead of retaining a flag
    ; that might survive turning, leaving the room, or retrying.
    ld a,[wHintBank]
    cp BANK(DemoTextHubMapFound)
    jr nz,.keyBox
    ld a,[wHint]
    cp LOW(DemoTextHubMapFound)
    jr nz,.keyBox
    ld a,[wHint+1]
    cp HIGH(DemoTextHubMapFound)
    jp z,HintHubMap
.keyBox:
    ; After the cover is removed, show the apparatus description before
    ; opening its four options. The current hint is the only continuation
    ; state: only a message button can continue to the choices.
    ld a,[wHintBank]
    cp BANK(DemoTextKeyBoxKnobs)
    jr nz,.commands
    ld a,[wHint]
    cp LOW(DemoTextKeyBoxKnobs)
    jr nz,.commands
    ld a,[wHint+1]
    cp HIGH(DemoTextKeyBoxKnobs)
    jr nz,.commands
    xor a
    ld [wHint],a
    ld [wHint+1],a
    ld [wHintWait],a
    jp Puzzle2
.commands:
    xor a
    ld [wHintWait],a
    ld [wRoomSubject],a
    ld [wCursor], a
    ld [wHint], a
    ld [wHint+1], a
    ld hl,wHintReturnMenu
    ld a,[hl]
    ld [hl],0
    and a
    jp z,OpenCommands
    cp $ff
    jp z,.dismiss
    ld [wMenu],a
    jp Refresh
.exhausted:
    ld hl,DemoTextExhausted
    jp ShowMoveHint

; Only a successful translation restarts the rest delay. Menu input and
; turns therefore work at zero and cannot accidentally delay recovery.
RecoverStamina:
    ld a,[wStamina]
    cp STAMINA_MAX
    ret nc
    ld hl,wStaminaWait
    ld a,[hl]
    and a
    jr z,.gain
    dec [hl]
    ret nz
.gain:
    ld [hl],STAMINA_REGEN_FRAMES
    ld hl,wStamina
    inc [hl]
    jp Refresh

OpenCommands:
    xor a
    ld [wCreakReady],a
    ld [wUseTool],a
    ld [wPuzzleTool],a
    call RoomExitDirection
    ld a,MENU_COMMAND
    jr z,.store
    ld a,MENU_ROOM_COMMAND
.store:
    ld [wMenu],a
    jp Refresh

MenuInput:
    ld a,[wMenu]
    cp MENU_ITEM_SELECT
    jp z,ToolInput
    ld a,[wUseTool]
    and a
    jr z,.regular
    ld a,[wJoyPressed]
    bit 5,a ; B from target selection returns to the same tool
    jp nz,ToolBack
.regular:
    ld a, [wJoyPressed]
    ld b, a
    and PAD_B
    jr z, .direction
    ld a, [wMenu]
    cp MENU_COMMAND
    jr z, .close
    cp MENU_ROOM_COMMAND
    jr z,.close
    cp MENU_PUZZLE_START
    jp nc,PuzzleBack
    ld a, [wCommand]
    ld [wCursor], a
    jr OpenCommands
.close:
    xor a
    ld [wMenu], a
    jp Refresh
.direction:
    call MenuDefinition
    inc hl
    inc hl
    ld a, [hli] ; number of choices
    and a
    ret z
    ld c, a
    ld a, [wCursor]
    bit 2, b ; up
    jr z, .down
    and a
    jr nz, .previous
    ld a, c
.previous:
    dec a
    jr .cursor
.down:
    bit 3, b ; down
    jr z, .confirm
    inc a
    cp c
    jr c, .cursor
    xor a
.cursor:
    ld [wCursor], a
    jp Refresh
.confirm:
    bit 4, b ; A
    ret z
    ld a, [wMenu]
    cp MENU_COMMAND
    jr z, OpenTargets
    cp MENU_ROOM_COMMAND
    jr z, OpenTargets
    cp MENU_PUZZLE_START
    jr nc,.puzzleChoice
    ld a,[wUseTool]
    and a
    jp nz,UseOnTarget
    ld [wPuzzleTool],a
    ld a,[wCursor]
    inc a
    ld [wRoomSubject],a
    dec a
    jr .dispatch
.puzzleChoice:
    ld a,[wCursor]
.dispatch:
    add a
    call OffsetHL
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ld a,1
    ld [wActionNoise],a
    xor a
    ld [wMenu], a
    jp hl

OpenTargets:
    ld a,[wCursor]
    ld [wCommand], a
    cp 1
    jp z,OpenToolList
    call FrontCreakTile
    jp z,InspectCreakFloor
OpenLocalTargets:
    call FacingLockedRefuge
    ld a,MENU_REFUGE_DOOR
    jr nz,.store
    call RoomTargetMenu
.store:
    ld [wMenu],a
    xor a
    ld [wCursor],a
    jp Refresh

; Entries are reported in this order. OR masks stay stable even after
; returning to the hub, so the tool selector can rebuild after any use.
ToolAvailability:
    dw wInventory
    db ITEM_MATCH
    dw wInventory
    db ITEM_OIL
    dw wInventory
    db ITEM_LANTERN
    dw wMechanisms
    db 1 << BOX_KEY_BIT
    dw wBottle
    db 1
    dw wMechanisms
    db $84 ; raw or prepared wick
    dw wSupplies
    db 1 ; filter cloth
    dw wSupplies
    db 2 ; counterweight
    dw wSupplies
    db 4 ; round tag
    dw wSupplies
    db 8 ; lantern cabinet key
    dw wExchangeHeld
    db 1
    dw wExchangeHeld
    db 2
    dw wExchangeHeld
    db 4
    dw wExchangeHeld
    db 8
    dw wExchangeRewards
    db 1
    dw wExchangeRewards
    db 2
    dw wClosetKeys
    db 1
    dw wClosetKeys
    db 2
    dw wClosetKeys
    db 4
    dw wClosetKeys
    db 8
    dw wHasCrystal
    db 1 ; the crystal stays selectable alongside other tools
    dw wHasCrystal
    db 1 ; the map is always received with the crystal; same save compatibility
    dw wExchangeRewards
    db 4 ; bottle cupboard key
ASSERT (@ - ToolAvailability) / 3 == TOOL_COUNT

OpenToolList:
    ld de,wToolList
    ld hl,ToolAvailability
    ld b,1
.scan:
    push de
    ld a,[hli]
    ld e,a
    ld a,[hli]
    ld d,a
    ld a,[de]
    and [hl]
    inc hl
    pop de
    jr z,.next
    ld a,b
    ld [de],a
    inc de
.next:
    inc b
    ld a,b
    cp TOOL_COUNT+1
    jr nz,.scan
    ld a,e
    sub LOW(wToolList) ; subtract offsets modulo 256, list is at most TOOL_COUNT bytes
    ld [wToolCount],a
    ld a,MENU_ITEM_NONE
    jr z,.open
    ld a,MENU_ITEM_SELECT
.open:
    ld [wMenu],a
    xor a
    ld [wCursor],a
    jp Refresh

ToolBack:
    xor a
    ld [wUseTool],a
    ld a,MENU_ITEM_SELECT
    ld [wMenu],a
    ld a,[wToolCursor]
    ld [wCursor],a
    jp Refresh

ToolInput:
    ld a,[wJoyPressed]
    bit 5,a
    jr z,.select
    ld a,1
    ld [wCursor],a
    jp OpenCommands
.select:
    ld b,a
    ld a,[wToolCount]
    ld c,a
    ld a,[wCursor]
    bit 2,b
    jr z,.down
    and a
    jr nz,.prev
    ld a,c
.prev:
    dec a
    jr .draw
.down:
    bit 3,b
    jr z,.confirm
    inc a
    cp c
    jr c,.draw
    xor a
.draw:
    ld [wCursor],a
    jp Refresh
.confirm:
    bit 4,b
    ret z
    ld [wToolCursor],a
    ld hl,wToolList
    call OffsetHL
    ld a,[hl]
    cp TOOL_CRYSTAL
    jr z,.crystalGuide
    cp TOOL_MAP
    jr z,.mapGuide
    ld [wUseTool],a
    jp OpenLocalTargets
.crystalGuide:
    ld hl,DemoTextGuideCrystal
    jr .guide
.mapGuide:
    ld hl,DemoTextGuideMap
.guide:
    ; These passive tools explain their effect rather than being applied
    ; to an object. No noise roll, target or room-subject image.
    xor a
    ld [wMenu],a
    ld [wRoomSubject],a
    ld [wUseTool],a
    ld [wPuzzleTool],a
    ld [wActionNoise],a
    jp ShowHint

; Resolve the same action pointer as Inspect, but dispatch only compatible
; tool/action pairs. A wrong target never executes its inspect handler.
UseOnTarget:
    ld a,[wCursor]
    inc a
    ld [wRoomSubject],a
    dec a
    add a
    call OffsetHL
    ld a,[hli]
    ld e,a
    ld d,[hl]
    ld a,[wUseTool]
    ld c,a
    xor a
    ld [wUseTool],a
    ld [wMenu],a
    ld [wCommand],a
    ld [wPuzzleTool],a
    ld a,c
    ld [wPuzzleTool],a
    ld hl,ToolTargets
.scan:
    ld a,[hli]
    and a
    jr z,.wrong
    cp c
    jr nz,.skip
    ld a,[hli]
    cp e
    jr nz,.skipHigh
    ld a,[hli]
    cp d
    jr nz,.skipHandler
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,1
    ld [wActionNoise],a
    jp hl
.skip:
    inc hl
.skipHigh:
    inc hl
.skipHandler:
    inc hl
    inc hl
    jr .scan
.wrong:
    ld a,1
    ld [wActionNoise],a
    jp HintWrongTool

ToolTargets:
    db 1
    dw InspectRite,UseMatch
    db 2
    dw InspectRite,FillRiteLantern
    db 3
    dw InspectRite,PlaceRiteLantern
    db 4
    dw GiveMatch,UseBoxKey
    db 5
    dw GiveOil,UseBottleForOil
    db 5
    dw InspectRinse,UseBottleToRinse
    db 6
    dw GiveLantern,UseWick
    db 6
    dw PrepareWick,PrepareWick
    db 7
    dw GiveOil,UseCloth
    db 8
    dw OpenBolt,UseWeight
    db 9
    dw InspectKeyBox,UseTag
    db 10
    dw InspectLanternCabinet,UseStoreKey
    db 11
    dw ExchangeGuest0,ExchangeGive0
    db 12
    dw ExchangeGuest1,ExchangeGive1
    db 13
    dw ExchangeGuest2,ExchangeGive2
    db 14
    dw ExchangeGuest3,ExchangeGive3
    db 15
    dw InspectRoundTagDrawer,ExchangeUnlock0
    db 16
    dw Puzzle7,ExchangeUnlock1
    db 17
    dw HintRefugeLocked,UnlockRefuge
    db 18
    dw HintRefugeLocked,UnlockRefuge
    db 19
    dw HintRefugeLocked,UnlockRefuge
    db 20
    dw HintRefugeLocked,UnlockRefuge
    db TOOL_BOTTLE_KEY
    dw TakeBottle,ExchangeUnlock2
    db 0

UnlockRefuge:
    ld a,[wMapRegion]
    add 16
    ld b,a
    ld a,[wPuzzleTool]
    cp b
    jr nz,.wrong
    call FacingLockedRefuge
    jr z,.wrong
    ld c,a ; selected door bit, low for first or high for second
    swap a
    or c
    and $0f
    ld hl,wClosetKeys
    and [hl]
    jr z,.wrong
    ld b,a ; one key per wing
    ld hl,wClosetOpened
    ld a,c
    or [hl]
    ld [hl],a
    ld c,a
    swap a
    and c
    and b
    jr z,.opened
    cpl
    ld hl,wClosetKeys
    and [hl]
    ld [hl],a ; remove the key only when both doors are unlocked
.opened:
    jp HintRefugeOpened
.wrong:
    ld a,2
    ld [wActionNoise],a
    jp HintWrongTool

MenuDefinition:
    ; 16-byte record: panel, count, four action pointers, panel bank.
    ld a,[wMenu]
    cp MENU_ITEM_SELECT+1
    jr nc,.extra
    dec a
    ld de,MenuDefinitions
    jr .index
.extra:
    sub MENU_ITEM_SELECT+1
    ld de,ExtraMenuDefinitions
.index:
    ld l,a
    ld h,0
    REPT 4
        add hl,hl
    ENDR
    add hl,de
    ret

InspectResident:
    ld a,[wLocation]
    ld hl,MapResidentBanks
    call OffsetHL
    ld b,[hl]
    ld a,[wLocation]
    add a
    ld hl,MapResidentPanels
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    jp ShowBankedHint

InspectHost:
    ld a,[wReturned]
    ld hl,DemoTextHost1
    and a
    jp z,ShowHint
    cp ITEM_MATCH
    ld hl,DemoTextHost2
    jp z,ShowHint
    cp ITEM_COMPLETE
    ld hl,DemoTextHost3
    jp nz,ShowHint
    ld hl,DemoTextHost4
    jp ShowHint

InspectRite:
    ld a,[wPuzzleBits+1]
    bit 2,a
    jp z,HintUseLanternHere
    bit 3,a
    jp z,HintUseOilHere
    jp HintUseMatchHere
UseMatch:
    ld a,[wPuzzleBits+1]
    and %00001100
    cp %00001100
    jp nz,HintNeedRite
    ld a,[wReturned]
    cp ITEM_COMPLETE
    ld hl,DemoTextRiteMissing
    jp nz,ShowHint
    xor a
    ld [wIntroPage],a ; reuse the story page index for the epilogue
    ld a,ST_CLEAR
    ld [wState],a
    jp Refresh

InspectRoundTagDrawer:
    ld a,[wExchangeUnlocked]
    bit 0,a
    jp z,HintNeedDrawerKey
    ld a,[wPuzzleBits]
    bit 1,a
    jp nz,HintDrawerTagUsed
    ld hl,wSupplies
    bit 2,[hl]
    jp nz,HintDrawerTagHeld
    set 2,[hl]
    ld hl,wPuzzleBits
    set 0,[hl]
    ld c,0
    jp PuzzleDoneText

ReadRoom:
    ld hl,DemoTextReadRoom
    jp ShowHint
ReadLaundry:
    jp HintReadLaundry
ReadKitchen:
    ld hl,DemoTextReadKitchen
    jp ShowHint
ReadOld:
    ld hl,DemoTextReadOld
    jp ShowHint

InspectKeyBox:
    ld a,[wPuzzleBits]
    bit 1,a ; the round tag opens the cover
    jp z,HintSocketDescription
    bit 2,a ; turning the knobs correctly opens the lid
    jr nz,TakeMatchKey
    xor a
    ld [wActionNoise],a ; describing the knobs is not an action
    jp HintKeyBoxKnobs
    ; When the opened box is examined again, retrieve the key.
TakeMatchKey:
    ld a,[wPuzzleBits]
    bit 2,a
    jp z,HintNeedKeyBox
    ld hl,wMechanisms
    bit BOX_OPEN_BIT,[hl]
    jr nz,.used
    bit BOX_KEY_BIT,[hl]
    jp nz,HintHaveItem
    set BOX_KEY_BIT,[hl]
    ld hl,DemoTextGotMatchKey
    jp ShowHint
.used:
    ld hl,DemoTextMatchKeyUsed
    jp ShowHint

OpenValve:
    ld a,[wPuzzleBits]
    bit 3,a
    jp z,HintNeedPipe
    bit 4,a
    jp z,HintNeedFilter
    ld hl,wMechanisms
    set 1,[hl]
    ld hl,DemoTextValveOpen
    jp ShowHint
PrepareWick:
    ld a,[wMechanisms]
    and $24 ; prepared or already placed
    jp nz,HintHaveItem
    ld hl,wMechanisms
    bit 7,[hl]
    jp z,HintNeedRawWick
    res 7,[hl]
    ld hl,wPuzzleBits
    set 6,[hl]
    ld hl,wMechanisms
    set 2,[hl]
    ld hl,DemoTextWickReady
    jp ShowHint
OpenFinalLatch:
    ld a,[wPuzzleBits]
    bit 7,a
    jp z,HintNeedFinalPuzzles
    ld a,[wPuzzleBits+1]
    and 3
    cp 3
    jp nz,HintNeedFinalPuzzles
    ld hl,wMechanisms
    set 3,[hl]
    ld hl,DemoTextFinalReady
    jp ShowHint

GiveMatch:
    ld hl,wMechanisms
    bit BOX_OPEN_BIT,[hl]
    jr nz,.collect
    call CheckMatchShelf
    jp z,HintShelfBlocksBox
    ld hl,DemoTextMatchLocked
    jp ShowHint
.collect:
    ld a,[wReturned]
    ld b,a
    ld a,[wInventory]
    or b
    and ITEM_MATCH
    ld hl,DemoTextMatchEmpty
    jp nz,ShowHint
    ld a,5 ; art-only slot following the four inspection targets
    ld [wRoomSubject],a
    ld hl,DemoTextGotMatch
    ld b,ITEM_MATCH
    jp Collect
UseBoxKey:
    call CheckMatchShelf
    jp z,HintShelfBlocksBox
    ld hl,wMechanisms
    bit BOX_KEY_BIT,[hl]
    ld hl,DemoTextMatchLocked
    jp z,ShowHint
    ld hl,wMechanisms
    res BOX_KEY_BIT,[hl]
    set BOX_OPEN_BIT,[hl]
    ld hl,DemoTextMatchUnlocked
    jp ShowHint
CheckMatchShelf:
    ld a,[wPuzzleBits+2]
    bit 2,a
    ret nz
    ld a,[wMechanisms]
    bit BOX_OPEN_BIT,a ; already collected under the old route
    ret
InspectMatchShelf:
    ld a,[wPuzzleBits+2]
    bit 2,a
    jp nz,HintShelfMoved
    bit 1,a
    jp z,Puzzle17
    jp Puzzle18

PlaceRiteLantern:
    ld hl,wPuzzleBits+1
    set 2,[hl]
    jp HintWindProtected
FillRiteLantern:
    ld hl,wPuzzleBits+1
    bit 2,[hl]
    jp z,HintNeedStand
    set 3,[hl]
    jp HintRiteOilFilled
InspectBells:
    ld a,[wPuzzleBits+1]
    bit 0,a ; finish wind prep first; bell sequence can then be paused
    jp z,HintNeedBellPrep
    jp Puzzle9

TakeBottle:
    ld a,[wInventory]
    bit 1,a
    jp nz,HintHaveItem
    ld a,[wBottle]
    and a
    jp nz,HintHaveItem
    ld a,[wPuzzleBits+2]
    bit 3,a
    jr nz,.opened
    ld a,[wExchangeUnlocked]
    bit 2,a
    jp z,HintBottleCabinetLocked
    jp Puzzle19 ; the unlocked cupboard is still stuck
.opened:
    ld a,1
    ld [wBottle],a
    ld hl,wPuzzleBits+1
    res 5,[hl]
    ld hl,DemoTextGotBottle
    jp ShowHint
GiveOil:
    ld a,[wPuzzleBits]
    bit 3,a
    jp z,Puzzle3
    bit 4,a
    jp z,HintNeedFilter
    ld a,[wPuzzleBits+1]
    bit 6,a
    jp z,Puzzle14
    ld hl,wMechanisms
    bit 1,[hl]
    jp nz,HintUseBottleHere
    set 1,[hl]
    jp HintOilReady
UseBottleForOil:
    ld a,[wBottle]
    and a
    ld hl,DemoTextNeedBottle
    jp z,ShowHint
    ld a,[wPuzzleBits]
    bit 3,a
    jp z,HintNeedPipe
    bit 4,a
    jp z,HintNeedFilter
    ld a,[wPuzzleBits+1]
    bit 5,a
    jp z,HintNeedRinse
    bit 6,a
    jp z,HintNeedVent
    ld a,[wMechanisms]
    bit 1,a
    ld hl,DemoTextNeedValve
    jp z,ShowHint
    ld a,[wInventory]
    bit 1,a
    jp nz,HintHaveItem
    xor a
    ld [wBottle],a
    ld b,ITEM_OIL
    ld hl,DemoTextGotOil
    jp Collect

GiveLantern:
    ld a,[wBolt]
    and a
    jp z,LanternBehindDoor
    ld a,[wInventory]
    bit 2,a
    jp nz,HintHaveItem
    ld a,[wMechanisms]
    bit 5,a
    jr nz,.recover
    ld a,[wPuzzleBits+2]
    bit 0,a
    jp z,Puzzle16
    ld hl,DemoTextNeedWick
    jp ShowHint
.recover:
    ld b,ITEM_LANTERN
    ld hl,DemoTextGotLantern
    jp Collect
UseWick:
    ld a,[wBolt]
    and a
    jp z,LanternBehindDoor
    ld a,[wMechanisms]
    bit 2,a
    jp z,HintNeedTrim
    ld a,[wPuzzleBits+2]
    bit 0,a
    jp z,HintNeedLid
    ld hl,wMechanisms
    res 2,[hl]
    set 5,[hl] ; wick installed; lantern can be recovered after capture
    ld b,ITEM_LANTERN
    ld hl,DemoTextGotLantern
Collect:
    ld a,[wInventory]
    and b
    jp nz,HintHaveItem
    ld a,[wInventory]
    or b
    ld [wInventory],a
    jp ShowHint
OpenBolt:
    ld a,[wMechanisms]
    bit 6,a
    jp z,HintNeedWeight
    ld a,[wPuzzleBits]
    bit 5,a
    jp z,Puzzle5
    ld a,[wBolt]
    and a
    jp nz,HintStoreKeyUsed
    ld hl,wSupplies
    bit 3,[hl]
    jp nz,HintHaveItem
    set 3,[hl]
    jp HintGotStoreKey

UseWeight:
    jp Puzzle15

TakeWeight:
    ld a,[wMechanisms]
    bit 6,a
    jp nz,HintHaveItem
    ld hl,wSupplies
    bit 1,[hl]
    jp nz,HintHaveItem
    set 1,[hl]
    jp HintGotWeight
InspectLanternCabinet:
    ld a,[wBolt]
    and a
    jp z,HintCabinetLocked
    jp HintCabinetAlreadyOpen
UseStoreKey:
    ld hl,wSupplies
    res 3,[hl]
    ld a,1
    ld [wBolt],a
    jp HintCabinetOpened
LanternBehindDoor:
    ld a,1 ; cabinet is the first target in both states
    ld [wRoomSubject],a
    jp HintLanternBehindDoor
TakeDrawerKey:
    ld b,0
    ld hl,DemoTextDrawerKeyFound
    ld c,BANK(DemoTextDrawerKeyFound)
    jr TakeEssentialKey
TakeShutterKey:
    ld b,1
    ld hl,DemoTextShutterKeyFound
    ld c,BANK(DemoTextShutterKeyFound)
    jr TakeEssentialKey
TakeBottleCabinetKey:
    ld a,[wPuzzleBits+2]
    bit 3,a
    jp nz,HintEssentialKeyGone ; already open in an older diary
    ld b,2
    ld hl,DemoTextBottleCabinetKeyFound
    ld c,BANK(DemoTextBottleCabinetKeyFound)
    jr TakeEssentialKey
TakeRawWick:
    ld hl,wMechanisms
    ld a,[hl]
    and $a4 ; raw, trimmed or installed
    jp nz,HintHaveItem
    set 7,[hl]
    jp HintWickFound
TakeEssentialKey:
    ld a,1
    inc b
    jr .shift
.double:
    add a
.shift:
    dec b
    jr nz,.double
    ld d,a
    ld a,[wExchangeUnlocked]
    ld e,a
    ld a,[wExchangeRewards]
    or e
    and d
    jp nz,HintEssentialKeyGone
    ld a,[wExchangeRewards]
    or d
    ld [wExchangeRewards],a
    ld b,c
    jp ShowBankedHint

TakeCloth:
    ld a,[wPuzzleBits]
    bit 4,a
    jp nz,HintHaveItem
    ld hl,wSupplies
    bit 0,[hl]
    jp nz,HintHaveItem
    set 0,[hl]
    jp HintGotCloth
InspectFilter:
    ld a,[wPuzzleBits]
    bit 4,a
    jp z,HintNeedFilter
    jp HintFilterReady
UseCloth:
    ld a,[wPuzzleBits]
    bit 3,a
    jp z,HintNeedPipe
    ld hl,wSupplies
    res 0,[hl]
    ld hl,wPuzzleBits
    set 4,[hl]
    jp HintFilterReady
UseTag:
    ld hl,wSupplies
    res 2,[hl]
    ld hl,wPuzzleBits
    set 1,[hl]
    jp HintCoverOpen
InspectRinse:
    jp HintUseBottleRinse
UseBottleToRinse:
    jp Puzzle13 ; choose whether to rinse and risk a clatter
InspectStand:
    jp HintUseLanternHere
InspectFill:
    ld a,[wPuzzleBits+1]
    bit 2,a
    jp z,HintNeedStand
    jp HintUseOilHere
HintHaveItem:
    ld hl,DemoTextHaveItem
    jp ShowHint
HintMissingBottle:
    ld hl,DemoTextNeedBottle
    jp ShowHint
HideInCloset:
    ; Taking cover turns the player to look out of this closet. The
    ; heading survives emerging and drives both the compass and the orb.
    ld a,[wLocation]
    ld hl,MapClosetFacing
    call OffsetHL
    ld a,[hl]
    cp $ff
    ret z
    ld [wFacing],a
    xor a
    ld [wRoomSubject],a
    ld a, ST_HIDE
    ld [wState], a
    jp Refresh
ShowHint:
    ld b,1
ShowBankedHint:
    xor a
    ld [wHintReturnMenu],a
    ld a,b
    ld [wHintBank],a
    ld a,l
    ld [wHint],a
    ld a,h
    ld [wHint+1],a
    ld a,$80|6 ; wait for draw, then 100 ms before accepting a new A/B edge
    ld [wHintWait],a
    jp Refresh

; Mark the next acknowledgement according to how the lock was reached.
; The inspection handler is also the target identity for key use.
HintRefugeLocked:
    ld hl,DemoTextRefugeLocked
    ld b,BANK(DemoTextRefugeLocked)
    call ShowBankedHint
    ld a,MENU_REFUGE_DOOR
    jr StoreHintReturnMenu
MoveRefugeLocked:
    call HintRefugeLocked
    jr MarkMoveHint
ShowMoveHint:
    call ShowHint
MarkMoveHint:
    ld a,$ff
StoreHintReturnMenu:
    ld [wHintReturnMenu],a
    ret

MACRO menu_record
    dw \1
    db \2
    dw \3, \4, \5
    IF _NARG == 6
        dw \6
    ELSE
        dw 0
    ENDC
    db BANK(\1)
    ds 4, 0
ENDM
MenuDefinitions:
    menu_record DemoTextCommands, 2, 0, 0, 0
    menu_record DemoTextNoTargets, 0, 0, 0, 0
    menu_record DemoTextHideCloset, 1, HideInCloset, 0, 0
    menu_record DemoTextHost, 1, InspectHost, 0, 0
    menu_record DemoTextRite, 1, InspectRite, 0, 0
    menu_record DemoTextLaundryNote, 1, ReadLaundry, 0, 0
    DEF MENU_MATCH_COVERED EQU 1+(@-MenuDefinitions)/16
    menu_record DemoTextMatchShelfCovered, 3, InspectMatchShelf, HintDesk, InspectResident
    menu_record DemoTextKitchenNote, 1, ReadKitchen, 0, 0
    menu_record DemoTextOil, 1, GiveOil, 0, 0
    menu_record DemoTextOldNote, 1, ReadOld, 0, 0
    menu_record DemoTextBolt, 1, OpenBolt, 0, 0
    menu_record DemoTextLanternCabinetClosed, 3, InspectLanternCabinet, HintDesk, HintScroll
    menu_record DemoTextBottle, 1, TakeBottle, 0, 0
    menu_record DemoTextGuest, 1, InspectResident, 0, 0
    menu_record DemoTextInspect4, 4, InspectMatchShelf, HintDesk, InspectResident, GiveMatch
    menu_record DemoTextRoomCommands, 2, 0, 0, 0
    menu_record DemoTextRoomNote, 1, ReadRoom, 0, 0
    menu_record DemoTextMatchKey, 1, TakeMatchKey, 0, 0
    menu_record DemoTextOilValve, 1, OpenValve, 0, 0
    menu_record DemoTextLanternCheck, 1, PrepareWick, 0, 0
    menu_record DemoTextFinalPrep, 1, OpenFinalLatch, 0, 0
    menu_record DemoTextItemNone, 0, 0, 0, 0
    menu_record DemoTextItemMatch, 0, 0, 0, 0
    menu_record DemoTextItemOilOnly, 0, 0, 0, 0
    menu_record DemoTextItemMatchOil, 0, 0, 0, 0
    menu_record DemoTextItemLanternOnly, 0, 0, 0, 0
    menu_record DemoTextItemMatchLantern, 0, 0, 0, 0
    menu_record DemoTextItemOilLantern, 0, 0, 0, 0
    menu_record DemoTextItemAll, 0, 0, 0, 0
    menu_record DemoTextMatchKeyCloset, 2, TakeMatchKey, HideInCloset, 0
    menu_record DemoTextBottleCloset, 2, TakeBottle, HideInCloset, 0
    menu_record DemoTextLanternCheckCloset, 2, PrepareWick, HideInCloset, 0
    menu_record DemoTextFinalPrepCloset, 2, OpenFinalLatch, HideInCloset, 0
    menu_record DemoTextGuestCloset, 2, InspectResident, HideInCloset, 0
    menu_record DemoTextItemKey, 0, 0, 0, 0
    menu_record DemoTextItemSelect, 0, 0, 0, 0
ASSERT (@ - MenuDefinitions) / 16 == MENU_ITEM_SELECT

PuzzleCancel:
    ; The explicit "do nothing" choice has the same effect as B.
    ; Dispatch normally marks an action; cancelling must never roll hearing.
    xor a
    ld [wActionNoise],a
PuzzleBack:
    call RoomTargetMenu
    ld [wMenu],a
    ld a,[wPuzzleTarget]
    ld [wCursor],a
    ld a,[wPuzzleTool]
    ld [wUseTool],a
    xor a
    ld [wRoomSubject],a
    jp Refresh

; A is a puzzle id. Keep partial sequences only for this same apparatus.
OpenPuzzle:
    ld c,a
    call PuzzleBit
    and [hl]
    jp nz,PuzzleDoneText
    ld a,c
    ld [wPuzzleMenuId],a
    add MENU_PUZZLE_START
    ld [wMenu],a
    ld a,[wCursor]
    ld [wPuzzleTarget],a
    xor a
    ld [wActionNoise],a ; just displaying a decision does not execute it
    ld [wCursor],a
    jp Refresh

; C id → HL byte and A mask, preserving C.
PuzzleBit:
    ld hl,wPuzzleBits
    bit 4,c
    jr nz,.third
    bit 3,c
    jr z,.byte
    inc hl
    jr .byte
.third:
    inc hl
    inc hl
.byte:
    ld a,c
    and 7
    ld b,a
    inc b
    ld a,1
    jr .test
.shift:
    add a
.test:
    dec b
    jr nz,.shift
    ret

PuzzleChoice0:
    xor a
    jr PuzzleChoice
PuzzleChoice1:
    ld a,1
    jr PuzzleChoice
PuzzleChoice2:
    ld a,2
    jr PuzzleChoice
PuzzleChoice3:
    ld a,3
PuzzleChoice:
    ld d,a
    ld a,[wPuzzleTarget]
    inc a
    ld [wRoomSubject],a
    ld a,[wPuzzleMenuId]
    ld c,a
    ld a,[wPuzzleId]
    cp c
    jr z,.same
    xor a
    ld [wPuzzleStep],a
    ld a,c
    ld [wPuzzleId],a
.same:
    ld a,c
    cp 9
    jr nz,.lookUp
    ld a,d
    and a
    call z,LoudPuzzleAction
.lookUp:
    ld a,c
    add a
    add a
    ld hl,PuzzleTrials
    call OffsetHL
    ld a,[wPuzzleStep]
    call OffsetHL
    ld a,[hli]
    cp d
    jr nz,.wrong
    ld a,[hl]
    cp $ff
    jr z,.done
    ld hl,wPuzzleStep
    inc [hl]
    jp HintNextPuzzle
.wrong:
    xor a
    ld [wPuzzleStep],a
    jp HintWrongPuzzle
.done:
    call PuzzleBit
    or [hl]
    ld [hl],a
    ld a,c
    cp 15
    jr nz,.notWeight
    ld hl,wSupplies
    res 1,[hl]
    ld hl,wMechanisms
    set 6,[hl]
    jr .loud
.notWeight:
    cp 14
    jr nz,.notValve
    ld hl,wMechanisms
    set 1,[hl]
    jr .loud
.notValve:
    cp 17
    jr nc,.loud
    cp 5
    jr z,.loud
    cp 3 ; seized oil spout cap
    jr z,.loud
    cp 13 ; bottle strikes the wooden basin
    jr nz,.resetStep
.loud:
    call LoudPuzzleAction
    jr .resetStep
.resetStep:
    xor a
    ld [wPuzzleStep],a
PuzzleDoneText:
    ld a,c
    add a
    add c
    ld hl,PuzzleSuccess
    call OffsetHL
    ld a,[hli]
    ld b,a
    ld a,[hli]
    ld h,[hl]
    ld l,a
    jp ShowBankedHint

; Choose an unlocked room other than the current tile. The LFSR seed comes
; from the hardware divider when the player starts/retries.
NewPatrolGoal:
    ld a,GHOST_PATROL
    ld [wGhostMode],a
    ld a,[wState]
    cp ST_HIDE
    jr z,.choose
    xor a ; ST_EXPLORE
    ld [wState],a
.choose:
    ld a,[MapPatrolCount]
    call GhostRandomBelow
    ld hl,MapPatrolList
    call OffsetHL
    ld a,[hl]
    ld b,a
    ld a,[wEnemy]
    cp b
    jr z,.choose
    ld a,b
    call LockedRefugeMask
    jr nz,.choose
    ld a,b
    ld [wGhostGoal],a
    jp Refresh

; A = exclusive upper bound (1..127), returns A in [0,bound).
GhostRandomBelow:
    ld b,a
.loop:
    call GhostRandomNext
    and $7f
    cp b
    jr nc,.loop
    ret

GhostRandomNext:
    ld a,[wGhostRng]
    srl a
    jr nc,.save
    xor $b8
.save:
    ld [wGhostRng],a
    ret

LoudPuzzleAction:
    ld a,3
    ld [wActionNoise],a
    ret

; An executed room action or a creaky floor step may alert a patrolling
; ghost once. Menus, ordinary corridor steps and taking cover are quiet.
GhostHearAction:
    ; Hearing uses only the active RAM map and fixed-bank helpers.
    ; Bank this routine so the small ROM0 rendering/input additions fit.
    ld a,BANK(GhostHearActionBanked)
    ld [MBC5_ROM_BANK_LO],a
    call GhostHearActionBanked
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret

PUSHS
SECTION "Ghost hearing", ROMX
GhostHearActionBanked:
    ; A menu can be opened by a dispatch that provisionally marks an
    ; action. Only a completed action (no menu displayed) may be heard.
    ld a,[wMenu]
    and a
    ret nz
    ld a,[wActionNoise]
    and a
    ret z
    ld a,[wState]
    cp ST_HIDE
    ret z
    ld a,[wGhostMode]
    cp GHOST_PATROL
    ret nz
    call RoomExitDirection
    jr nz,.room
    ; Creaky floor steps always make a loud sound. Normal corridor
    ; actions are quiet, while room actions use their existing roll.
    ld a,[wActionNoise]
    cp 4
    ret nz
    jr .distanceStart
.room:
    ld a,[wActionNoise]
    cp 3
    jr z,.distanceStart
    call GhostRandomNext
    cp NOISE_CHANCE_LIMIT
    ret nc
.distanceStart:
    ; Distance and destination both use the exact sound source, whether
    ; a corridor tile or a room. There is no doorway-only detour.
    ld a,[wEnemy]
    call SquaredEnemyDistance
    ; Hearing and heartbeat always use the same outer radius.
    cp HEARTBEAT_RANGE * HEARTBEAT_RANGE + 1
    ret nc
    push af
    ld a,NOISE_NOTICE_FRAMES
    ld [wNoiseNotice],a
    ld a,[wLocation]
    ld [wGhostGoal],a
    pop af
    cp NOISE_NEAR_RANGE * NOISE_NEAR_RANGE + 1
    jr nc,.investigate
    ; Nearby noise retains the last-known position pursuit and warning.
    ; Distant noise goes to the same fixed source at patrol speed.
    ld a,GHOST_LAST
    ld [wGhostMode],a
    ld a,ST_CHASE
    ld [wState],a
    jp GhostAlert
.investigate:
    ld a,GHOST_LISTEN
    ld [wGhostMode],a
    ld a,PATROL_STEP_FRAMES
    ld [wTimer],a
    jp Refresh

POPS

; Z when the hero is found straight ahead within five traversable sight
; edges. Sight edges stop at all partitions even though movement can use doors.
GhostSeesHero:
    ld a,[wGhostFacing]
    ld e,a
    ld a,GHOST_SIGHT
    ld d,a
    ld a,[wEnemy]
.loop:
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld bc,MapSightNeighbors
    add hl,bc
    ld a,e
    call OffsetHL
    ld a,[hl]
    cp $ff
    jr z,.notSeen
    ld b,a
    ld a,[wLocation]
    cp b
    ret z
    ld a,b
    dec d
    jr nz,.loop
.notSeen:
    or 1
    ret

GhostObserve:
    ld a,[wState]
    cp ST_HIDE
    jr z,.lost
    call GhostSeesHero
    jr nz,.lost
    ld a,[wLocation]
    ld [wGhostGoal],a
    ld a,[wGhostMode]
    cp GHOST_TRACK
    ret z
    ld b,a
    ld a,GHOST_TRACK
    ld [wGhostMode],a
    ld a,ST_CHASE
    ld [wState],a
    ld a,b
    cp GHOST_TRACK
    jp c,GhostAlert
    cp GHOST_LISTEN
    jp nc,GhostAlert
.reacquire:
    ; Briefly breaking sight does not restart the warning delay.
    ld a,[wGhostWarn]
    and a
    jp nz,Refresh
    ld a,[wTimer]
    cp CHASE_STEP_FRAMES
    jp c,Refresh
    ld a,CHASE_STEP_FRAMES
    ld [wTimer],a
    jp Refresh
.lost:
    ld a,[wGhostMode]
    cp GHOST_TRACK
    ret nz
    ; Update on the one frame that visibility is broken (e.g. stepping
    ; around a T-junction), then never read the hero's location for this goal.
    ld a,[wLocation]
    ld [wGhostGoal],a
    ld a,GHOST_LAST
    ld [wGhostMode],a
    jp Refresh

GhostAlert:
    ld a,1
    ld [wGhostWarn],a
    ld a,SPOTTED_WAIT_FRAMES
    ld [wTimer],a
    jp Refresh

; Tick the two patrols using the same state machine, but never share
; warning timers, targets, RNG, or the lost-sight search list.
SwapGhosts:
    ld hl,wGhostActive
    ld de,wGhostSecond
    ld b,GHOST_RECORD_SIZE
.loop:
    ld a,[de]
    ld c,[hl]
    ld [hli],a
    ld a,c
    ld [de],a
    inc de
    dec b
    jr nz,.loop
    ret

; Return Z if neither ghost is tracking, pursuing the last sighting,
; or searching. The shared hero state is reconciled after both ticks.
AnyGhostChasing:
    ld a,[wGhostMode]
    cp GHOST_TRACK
    jr c,.second
    cp GHOST_LISTEN
    jr c,.yes
.second:
    ld a,[wGhostCount]
    cp 2
    jr nz,.no
    ld a,[wGhostMode2]
    cp GHOST_TRACK
    jr c,.no
    cp GHOST_LISTEN
    jr c,.yes
.no:
    xor a
    ret
.yes:
    ld a,1
    and a
    ret

GhostTickAll:
    call GhostHearAction
    call GhostTick
    ld a,[wState]
    cp ST_CAUGHT
    ret z
    ld a,[wGhostCount]
    cp 2
    ret nz
    call SwapGhosts
    call GhostHearAction
    call GhostTick
    call SwapGhosts
    ld a,[wState]
    cp ST_HIDE
    ret z
    cp ST_CAUGHT
    ret z
    call AnyGhostChasing
    ld b,ST_EXPLORE
    jr z,.state
    ld b,ST_CHASE
.state:
    ld a,[wState]
    cp b
    ret z
    ld a,b
    ld [wState],a
    jp Refresh

GhostTick:
    ld a,[wGhostMode]
    and a
    ret z
    call GhostContact
    jp z,Caught
    call GhostObserve
    ld hl,wTimer
    dec [hl]
    jp nz,PathWarm
    xor a
    ld [wGhostWarn],a
    ld a,[wGhostMode]
    cp GHOST_TRACK
    jr z,.fast
    cp GHOST_LAST
    jr z,.fast
    ld [hl],PATROL_STEP_FRAMES
    jr .move
.fast:
    ld [hl],CHASE_STEP_FRAMES
.move:
    ld a,[wGhostGoal]
    ld b,a
    ld a,[wEnemy]
    cp b
    jr z,.arrived
    call PathStep
    cp $ff
    jp z,NewPatrolGoal
    ld c,a
    call LockedRefugeMask
    jr nz,.blockedRefuge
    ; Face the direction actually travelled, not the bearing to the goal.
    ld a,[wEnemy]
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld de,MapNeighbors
    add hl,de
    ld e,0
.heading:
    ld a,[hli]
    cp c
    jr z,.step
    inc e
    jr .heading
.step:
    ld a,e
    ld [wGhostFacing],a
    ld a,c
    ld [wEnemy],a
    call GhostContact
    jp z,Caught
    call GhostObserve
    ld a,[wGhostGoal]
    ld b,a
    ld a,[wEnemy]
    cp b
    jp nz,Refresh
.arrived:
    ld a,[wGhostMode]
    cp GHOST_PATROL
    jp z,NewPatrolGoal
    cp GHOST_LAST
    jr z,BuildGhostSearch
    cp GHOST_SEARCH
    jr z,NextGhostSearch
    cp GHOST_LISTEN_WAIT
    jp z,NewPatrolGoal
    cp GHOST_LISTEN
    jp nz,Refresh
    ld a,GHOST_LISTEN_WAIT
    ld [wGhostMode],a
    ld a,NOISE_LISTEN_WAIT_FRAMES
    ld [wTimer],a
    jp Refresh
.blockedRefuge:
    ld a,[wGhostMode]
    cp GHOST_SEARCH
    jp z,NextGhostSearch
    jp NewPatrolGoal

GhostContact:
    ld a,[wState]
    cp ST_HIDE
    jr z,.hidden
    ld a,[wEnemy]
    ld b,a
    ld a,[wLocation]
    cp b
    ret
.hidden:
    or 1
    ret

; Use the loss cell's precomputed doorway and junction candidates. The
; search is anchored here; reaching a candidate never starts another list.
BuildGhostSearch:
    ld a,PATROL_STEP_FRAMES
    ld [wTimer],a
    ld a,GHOST_SEARCH
    ld [wGhostMode],a
    ld a,[wMapRegion]
    ld hl,SearchBankTable
    ld de,SearchAddressTable
    call SelectMapTable
    ld a,[wEnemy]
    add a
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,[hli]
    ld [wGhostSearchCount],a
    and a
    jr z,.restore
    ld c,a
    ld b,0
    ld de,wGhostSearch
    call CopyRAM
.restore:
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
NextGhostSearch:
    ld a,[wGhostSearchCount]
    and a
    jp z,NewPatrolGoal
    call GhostRandomBelow
    ld hl,wGhostSearch
    call OffsetHL
    ld a,[hl]
    ld [wGhostGoal],a
    push hl
    ld hl,wGhostSearchCount
    dec [hl]
    ld a,[hl]
    ld hl,wGhostSearch
    call OffsetHL
    ld a,[hl]
    pop hl
    ld [hl],a
    jp Refresh

PathStep: ; A = start, B = destination; preserves BC and DE.
    push bc
    push de
    push af
    ld a,BANK(RouteNext)
    ld [MBC5_ROM_BANK_LO],a
    pop af
    call RouteNext
    jr RouteReturn

PathWarm: ; Goal stays valid while the movement timer counts down.
    push bc
    push de
    ld a,BANK(RouteNext)
    ld [MBC5_ROM_BANK_LO],a
    ld a,[wGhostGoal]
    ld b,a
    ld a,[wEnemy]
    ld c,$ff
    ld d,4 ; at most four cells per frame per ghost
    call RouteFindBudget
    jr RouteReturn

RouteReturn:
    push af
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    pop af
    pop de
    pop bc
    ret

Caught:
    xor a
    ld [wMoveQueued],a
    ld [wNoiseNotice],a
    ld [wFloorOpen],a
    ld [wMenu], a
    ld [wPaused],a
    ld a,CAUGHT_WAIT_FRAMES
    ld [wCaughtWait],a
    ld a, ST_CAUGHT
    ld [wState], a
    call StopMoveSound
    call ResetHeartbeatRange
    call CaughtSound
    jp Refresh

HiddenInput:
    ; A fresh press is the only way out. GhostTick immediately applies
    ; ordinary contact rules after the player leaves cover.
    ld a,[wJoyPressed]
    and PAD_A
    ret z
    call AnyGhostChasing
    jr z,.quiet
    ld a,ST_CHASE
    jr .resume
.quiet:
    xor a ; ST_EXPLORE
.resume:
    ld [wState],a
    ; Return immediately to the normal room view. Do not require a
    ; second acknowledgment before the player can move away.
    xor a
    ld [wHint],a
    ld [wHint+1],a
    ld [wHintWait],a
    ld a,1
    ld [wShowArrival],a
    jp Refresh

; Native DMG noise cues. The original footfall is now the first
; heartbeat strike. The second is the same two-part cue, slightly quieter.
SoundInit:
    xor a
    ld [wMoveSoundFrames],a
    ld [wMoveSoundPending],a
    ld [wHeartSoundFrames],a
    ld [wHeartHostEnabled],a
    ld [wHeartHostSerial],a
    ld [wHeartHostCue],a
    ld [wCaughtHostEnabled],a
    ld [wCaughtHostSerial],a
    ld [wCaughtHostActive],a
    ld [wHubHost],a
    ld [wHubWanted],a
    ld [wHubNative],a
    ld a,$48
    ld [wHeartHostMagic],a
    xor a
    ldh [$ffff],a ; no sound IRQ
    ldh [$ff07],a ; timer disabled
    ld a,$80
    ldh [rAUDENA],a
    ld a,$77
    ldh [rAUDVOL],a
    ld a,$bb ; CH1/2/4 to both speakers, unused CH3 disconnected
    ldh [rAUDTERM],a
    xor a
    ldh [rAUD3ENA],a
    ldh [rAUD3LEVEL],a
    ret

ResetHeartbeatRange:
    xor a
    ld [wHeartbeatFrame],a
    jp StopHeartbeat

INCLUDE "movement-sound.inc"

CaughtSound:
    ld a,1
    ld [wCaughtHostActive],a
    ld hl,wCaughtHostSerial
    inc [hl]
    ld a,[wCaughtHostEnabled]
    and a
    ret nz
    ; DMG arrangement of cue C: short impact under two clashing notes.
    ld a,$20
    ldh [rAUD4POLY],a
    ld a,$62
    ldh [rAUD4ENV],a
    ld a,$80
    ldh [rAUD4GO],a
    xor a
    ldh [rAUD1SWEEP],a
    ld a,$40 ; 25% pulse
    ldh [rAUD1LEN],a
    ldh [rAUD2LEN],a
    ld a,$f7 ; descending envelopes; hardware fades without retriggering
    ldh [rAUD1ENV],a
    ld a,$d7
    ldh [rAUD2ENV],a
    ld a,LOW(2048 - 131072 / 277)
    ldh [rAUD1LOW],a
    ld a,LOW(2048 - 131072 / 296)
    ldh [rAUD2LOW],a
    ld a,$86
    ldh [rAUD1HIGH],a
    ldh [rAUD2HIGH],a
    ret

StopCaughtSound:
    ld a,[wCaughtHostActive]
    and a
    ret z
    xor a
    ld [wCaughtHostActive],a
    ldh [rAUD1ENV],a
    ldh [rAUD2ENV],a
    ldh [rAUD4ENV],a
    ret

OffsetHL:
    add l
    ld l, a
    ret nc
    inc h
    ret

; HL is the 16-bit pose index: location * 4 + facing.
PoseIndex:
    ld a,[wLocation]
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ld a,[wFacing]
    jp OffsetHL

BuildImage:
    xor a
    ld [wDirty], a
    ld [wDrawRow], a
    ld [wCrystalSprites],a
    ld [wCrystalOAMDirty],a
    ld [wSpiritDepth],a
    ld a,[wFloorOpen]
    ld [wFloorRendering],a
    and a
    jr z,.level
    ld a,BANK(FloorView)
    ld [MBC5_ROM_BANK_LO],a
    call FloorView
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    jp .view
.level:
    ld a, [wState]
    cp ST_HIDE
    jp z, .dark
    cp ST_TITLE
    jr z,.title
    cp ST_CLEAR
    jp z,.ending
    cp ST_CAUGHT
    jp z,.caught
    cp ST_INTRO
    jr nz,.pose
    ld a,[wIntroPage]
    and a
    jp z,.ordinary ; same real room before the innkeeper speaks
    ld hl,DEMO_INTRO_HOST_POPUP ; reuse ordinary exploration portrait
    jp .view
.title:
    ld hl,DEMO_TITLE_VIEW
    jp .view
.pose:
    ld a,[wPaused]
    and a
    jr nz,.ordinary
    ld a,[wMenu]
    cp MENU_DIARY
    jr z,.subject ; keep the selected desk visible in the diary menu
    cp MENU_PUZZLE_START
    jr nc,.subject
    and a
    jr nz,.ordinary
    ld a,[wHint]
    ld b,a
    ld a,[wHint+1]
    or b
    jr z,.ordinary
.subject:
    ld a,[wRoomSubject]
    and a
    jr z,.ordinary
    dec a
    ld c,a
    ld a,[wMapRegion]
    cp 4
    jr nz,.normalSubject
    ld a,[wLocation]
    cp FINAL_RITE
    jr nz,.normalSubject
    ld a,c
    and a
    jr nz,.normalSubject
    ld a,[wPuzzleBits+1]
    bit 2,a
    jr z,.normalSubject
    ld hl,DemoRitePlacedView
    ld a,[hli]
    ld h,[hl]
    ld l,a
    jr .view
.normalSubject:
    ld a,[wLocation]
    add a
    ld hl,MapRoomSubjectViews
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,h
    or l
    jr z,.ordinary
    ; Independent inspection art has one index per target.
    ld a,c
    add a
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,h
    or l
    jr nz,.view
.ordinary:
    call GlobalPose
    jr .view
.dark:
    ld a,[wLocation]
    ld b,a
    add a
    ld hl,MapHiddenViews
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,b
    call GhostAtCell
    jr nz,.view
    inc hl ; occupied version of this slit view
    jr .view
.ending:
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ld hl,EndingViews
    call StoryPageWord
    jr .view
.caught:
    ld hl,DEMO_CAPTURE_VIEW
.view:
    ld a,l
    ld [wViewPending],a
    ld a,h
    ld [wViewPending+1],a
    xor a
    ld [wUploadLeft],a
    ld [wPopupFlag],a
    ld [wPopupOutside],a
    ld [wPopupBank],a
    ld a,[wViewActive]
    cp l
    jr nz,.new
    ld a,[wViewActive+1]
    cp h
    jr z,.baseView
.new:
    ld a,[wImageTileMode]
    xor LCDCF_BG8000
    ld [wImageTileMode],a
    ld a,$90
    jr z,.dest
    ld a,$80
.dest:
    ld [wUploadDest+1],a
    xor a
    ld [wUploadDest],a
    inc a ; nonzero until we know the total art count
    ld [wUploadLeft],a
.baseView:
    ; A popup view refers to standalone art. Use its real room pose as
    ; the base, whose outside-visible tile IDs occupy the first slots.
    ld a,h
    cp HIGH(DEMO_POPUP_FIRST)
    jr nz,.loadBase
    ld a,l
    cp LOW(DEMO_POPUP_FIRST)
    jr c,.loadBase
    cp LOW(DEMO_POPUP_END)
    jr nc,.loadBase
    ld a,1
    ld [wPopupFlag],a
    call GlobalPose
.loadBase:
    ld a,h
    cp HIGH(DEMO_BASE_VIEW_COUNT)
    jr c,.runtime
    jr nz,.static
    ld a,l
    cp LOW(DEMO_BASE_VIEW_COUNT)
    jr c,.runtime
.static:
    call ReadViewArt
    ld a,b
    ld [wTotalArtCount],a
    ld a,c
    ld [wUploadBank],a
    ld de,wImage
    ld bc,DEMO_VIEW_SIZE
    ld a,[wFloorRendering]
    and a
    jr z,.copyView
    ld bc,DEMO_ROW_WIDTH*16
.copyView:
    call CopyRAM
    ld a,l
    ld [wDecodeSource],a
    ld a,h
    ld [wDecodeSource+1],a
    ld a,[wPopupFlag]
    and a
    call nz,ComposePopup
    ld a,[wUploadLeft]
    and a
    jp z,.noDecode
    ld a,[wTotalArtCount]
    ld [wUploadLeft],a
    ld hl,wDecodedArt
    ld a,l
    ld [wDecodeDest],a
    ld [wUploadSource],a
    ld a,h
    ld [wDecodeDest+1],a
    ld [wUploadSource+1],a
    xor a
    ld [wDecodedTiles],a
    ld [wUploadedTiles],a
    ld [wDecodeDone],a
    jp .noDecode
.runtime:
    ; A new pose is rendered in bounded chunks between input ticks.
    ld a,[wUploadLeft]
    and a
    jr z,.runtimeCopy
    jp BeginRuntimeScene
.finishRuntime:
    ld a,1
    ld [wUploadLeft],a ; distinguish new render from same-pose HUD refresh
.runtimeCopy:
    ld hl,wRuntimeMap
    ld de,wImage
    ld bc,DEMO_VIEW_SIZE
    call CopyRAM
    ld a,[wRuntimeCount]
    ld [wTotalArtCount],a
    ld a,[wPopupFlag]
    and a
    jr z,.runtimeCount
    ld a,[wRuntimeCount]
    ld [wPopupOutside],a
    call ComposePopup
.runtimeCount:
    ld a,[wUploadLeft]
    and a
    jr z,.noDecode
    ; Runtime base art may already have been streamed during generation.
    ld a,[wUploadedTiles]
    ld b,a
    ld a,[wTotalArtCount]
    sub b
    ld [wUploadLeft],a
    ld a,[wRuntimeCount]
    ld [wDecodedTiles],a
    ld a,[wPopupFlag]
    and a
    jr nz,.runtimePopup
    ld a,1
    ld [wDecodeDone],a
    jr .noDecode
.runtimePopup:
    ld a,[wPopupBank]
    ld [wUploadBank],a
    xor a
    ld [wPopupBank],a
    ld [wDecodeDone],a
    ld a,[wPopupSource]
    ld [wDecodeSource],a
    ld a,[wPopupSource+1]
    ld [wDecodeSource+1],a
    ld a,[wRuntimeCount]
    swap a
    ld b,a
    and $f0
    ld [wDecodeDest],a
    ld a,b
    and $0f
    add HIGH(wDecodedArt)
    ld [wDecodeDest+1],a
.noDecode:
    ld a,[wFloorRendering]
    and a
    jr z,.normalText
    ld a,BANK(FloorCompose)
    ld [MBC5_ROM_BANK_LO],a
    call FloorCompose
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret
.normalText:
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ; Start with the one shared empty frame, then decode the selected
    ; caption's glyph codes directly from its ROM bank.
    ld hl,DemoTextFrame
    ld de,wImage+DEMO_VIEW_SIZE
    ld bc,DEMO_TEXT_SIZE
    call CopyRAM
    call TextPointer
    ld a,[hli]
    and a
    jr z,.captionRows
    ld a,DEMO_TEXT_ARROW_CORNER
    ld [wImage+DEMO_VIEW_SIZE+DEMO_TEXT_SIZE-1],a
.captionRows:
    FOR R,4
        ld de,wImage+DEMO_VIEW_SIZE+DEMO_ROW_WIDTH*(2+2*R)+1
        call ComposeTextRow
    ENDR
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ld a,[wState]
    cp ST_TITLE
    jr z,.titleCursor
    call DrawSpirit
    call DrawCompass
    ld a, [wPaused]
    and a
    ret nz
    ld a, [wMenu]
    and a
    jr z,.hud
    cp MENU_ITEM_SELECT
    jr nz,.nonToolList
    call DrawToolList
    jr .selection
.nonToolList:
    cp MENU_ITEM_NONE
    jr c,.selection
    cp MENU_ITEM_ALL+1
    jr c,.hud
    cp MENU_ITEM_KEY
    jr z,.hud
.selection:
    cp MENU_EMPTY
    jr z,.hud
    ld a,[wMenu]
    cp MENU_DIARY
    jr z,.drawerCursor
    cp MENU_PUZZLE_START
    jr c,.plainCursor
    sub MENU_PUZZLE_START
    ld hl,PuzzleHeadingRows
    call OffsetHL
    ld a,[wCursor]
    add [hl]
    jr .cursorFull
.plainCursor:
    cp MENU_ITEM_SELECT
    ld a,[wCursor]
    jr nz,.cursorFull
    and 3
    jr .cursorFull
.titleCursor:
    ld a,[wCursor]
    and a
    ld hl,wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS+2)+1
    jr z,.titleMark
    ld de,DEMO_ROW_WIDTH*2
    add hl,de
.titleMark:
    ld [hl],DEMO_MENU_CURSOR
    ; Title-only extra glyph row replaces the bottom frame border
    ; without changing the photo, selection rows, or no-save caption.
    ld hl,DemoTitleCreditRow
    ld de,wImage+DEMO_VIEW_SIZE+DEMO_TEXT_SIZE-DEMO_ROW_WIDTH
    ld bc,DEMO_ROW_WIDTH
    jp CopyRAM
.drawerCursor:
    ld a,[wCursor]
    inc a ; line 1 is a non-selectable inspection description
.cursorFull:
    ld hl, wImage+DEMO_ROW_WIDTH*(DEMO_VIEW_ROWS+2)+1
    ld de, DEMO_ROW_WIDTH*2
.cursorRow:
    and a
    jr z, .drawCursor
    add hl, de
    dec a
    jr .cursorRow
.drawCursor:
    ld [hl], DEMO_MENU_CURSOR
    ; Fall through so the fourth line remains visible even in a menu.

.hud:
    call DrawNoiseNotice
    call DrawSpottedWarning
    call DrawStamina
    jp DrawCrystal

GlobalPose:
    ld a,[wLocation]
    add a
    ld hl,MapGlobalId
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    add hl,hl
    add hl,hl
    ld a,[wFacing]
    jp OffsetHL

; HL=view index. Return HL=map in selected ROM bank, B=private count, C=bank.
ReadViewArt:
    ld a,BANK(DemoViewBanks)
    ld [MBC5_ROM_BANK_LO],a
    push hl
    ld de,DemoViewCounts
    add hl,de
    ld b,[hl]
    pop hl
    push hl
    ld de,DemoViewBanks
    add hl,de
    ld c,[hl]
    pop hl
    add hl,hl
    ld de,DemoViews
    add hl,de
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ld a,c
    ld [MBC5_ROM_BANK_LO],a
    ret

ComposePopup:
    ld a,[wViewPending]
    ld l,a
    ld a,[wViewPending+1]
    ld h,a
    call ReadViewArt
    ld a,c
    ld [wPopupBank],a
    ld a,[wPopupOutside]
    add b
    ld [wTotalArtCount],a
    push hl
    ld bc,DEMO_POPUP_Y*DEMO_ROW_WIDTH+DEMO_POPUP_X
    add hl,bc
    ld de,wImage+DEMO_POPUP_Y*DEMO_ROW_WIDTH+DEMO_POPUP_X
    ld a,DEMO_POPUP_H
.row:
    push af
    ld b,DEMO_POPUP_W
.col:
    ld a,[hli]
    bit 7,a
    jr nz,.shared
    ld c,a
    ld a,[wPopupOutside]
    add c
.shared:
    ld [de],a
    inc de
    dec b
    jr nz,.col
    ld bc,DEMO_ROW_WIDTH-DEMO_POPUP_W
    add hl,bc
    ld a,e
    add c
    ld e,a
    jr nc,.next
    inc d
.next:
    pop af
    dec a
    jr nz,.row
    pop hl
    ld de,DEMO_VIEW_SIZE
    add hl,de
    ld a,l
    ld [wPopupSource],a
    ld a,h
    ld [wPopupSource+1],a
    ret

 ; Text code stream: HL=source, DE=base glyph start in WRAM.
; The two combining marks go in the tile row directly above their glyph.
ComposeTextRow:
    ld a,[hli]
    cp $7f
    ret z
    cp DEMO_TEXT_DAKUTEN
    jr z,.mark
    cp DEMO_TEXT_HANDAKUTEN
    jr z,.mark
    cp 10
    jr nc,.glyph
    ld b,a
    ld a,[wPopupOutside]
    add b
.glyph:
    ld [de],a
    inc de
    jr ComposeTextRow
.mark:
    push hl
    ld h,d
    ld l,e
    ld bc,-DEMO_ROW_WIDTH
    add hl,bc
    ld [hl],a
    pop hl
    jr ComposeTextRow

; DE=destination, B=number of tiles to erase. Preserve HL.
BlankTextTiles:
    ld a,DEMO_TRANSPARENT_TILE
.loop:
    ld [de],a
    inc de
    dec b
    jr nz,.loop
    ret

; These two entry points are called with the normal ROM bank selected.
; The compass/heartbeat logic is fixed-bank independent, so keep the
; dual-orb compositor in switchable ROM to leave space for other gameplay.
CrystalTick:
    ld a,BANK(CrystalTickBanked)
    ld [MBC5_ROM_BANK_LO],a
    call CrystalTickBanked
    jr CrystalReturnBank
DrawCrystal:
    ld a,BANK(DrawCrystalBanked)
    ld [MBC5_ROM_BANK_LO],a
    call DrawCrystalBanked
CrystalReturnBank:
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret

CrystalCoordinates:
    add a
    ld hl,MapCrystalXY
    jp OffsetHL

; A = enemy cell, returns saturated squared distance in A.
SquaredEnemyDistance:
    push af
    ld a,[wLocation]
    call CrystalCoordinates
    ld d,[hl]
    inc hl
    ld e,[hl]
    pop af
    call CrystalCoordinates
    ld a,[hli]
    sub d
    push hl
    call AxisSquared
    ld b,a
    pop hl
    ld a,[hl]
    sub e
    call AxisSquared
    add b
    ret

AxisSquared:
    jr nc,.absolute
    cpl
    inc a
.absolute:
    cp 10
    jr nc,.cap
    ld hl,CrystalSquares
    call OffsetHL
    ld a,[hl]
    ret
.cap:
    ld a,100
    ret

CrystalSquares:
    db 0,1,4,9,16,25,36,49,64,81

PUSHS
SECTION "Dual crystal and heartbeat", ROMX

; Track the phase of each ghost separately. The heartbeat uses only the
; minimum squared distance, even when either direction is outside the orb.
CrystalTickBanked:
    ld a,[wHasCrystal]
    and a
    jr z,.silent
    ld a,[wGhostMode]
    and a
    jr z,.silent
    ld a,[wState]
    cp ST_CAUGHT
    jr z,.silent
    ld a,[wEnemy]
    call SquaredEnemyDistance
    ld [wCrystalNearest],a
    ld hl,wCrystalFrame
    call CrystalPulseTick
    ld a,[wGhostCount]
    cp 2
    jr nz,.noSecond
    ld a,[wGhostMode2]
    and a
    jr z,.noSecond
    ld a,[wEnemy2]
    call SquaredEnemyDistance
    ld b,a
    ld a,[wCrystalNearest]
    cp b
    jr c,.second
    ld a,b
    ld [wCrystalNearest],a
.second:
    ld a,b
    jr .tickSecond
.noSecond:
    ld a,100
.tickSecond:
    ld hl,wCrystalFrame2
    call CrystalPulseTick
    ld a,[wCrystalNearest]
    call CrystalBandForDistance
    ld a,d
    call HeartbeatRangeTick
    ; A phase-only change does not rebuild the entire background map.
    ; Wait until the currently visible scene is stable, then prepare
    ; the four OAM tile indices for the next VBlank. A full scene swap
    ; still composes the orb together with its matching view direction.
    ld a,[wCrystalPulseDirty]
    and a
    ret z
    ld a,[wFloorOpen]
    and a
    ret nz
    ld a,[wPaused]
    and a
    ret nz
    ld a,[wDirty]
    and a
    ret nz
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    call DrawCrystalBanked
    ld a,1
    ld [wCrystalOAMDirty],a
    ret
.silent:
    ld a,100
    ld [wCrystalNearest],a
    ld hl,wCrystalFrame
    call CrystalPulseTick
    jr .noSecond

; A=squared distance, HL=frame/half/dim state for one ghost.
CrystalPulseTick:
    push hl
    call CrystalBandForDistance
    pop hl
    ld b,a
    inc hl
    ld a,[hl]
    ld [hl],b
    ld c,a
    ld a,b
    and a
    jr z,.clear
    ld a,c
    and a
    jr z,.first
    dec hl
    inc [hl]
    ld a,[hl]
    cp b
    ret c
    xor a
    ld [hli],a
    inc hl
    ld a,[hl]
    xor 1
    ld [hl],a
    jr .changed
.clear:
    ld a,c
    and a
    ret z
.first:
    dec hl
    xor a
    ld [hli],a
    inc hl
    ld [hl],a
.changed:
    ld a,1
    ld [wCrystalPulseDirty],a
    ret

; A = frames per pulse, B = capped squared distance. Start immediately
; on entering range without resetting or speeding up the crystal blink.
HeartbeatRangeTick:
    ld c,a
    ld a,b
    cp HEARTBEAT_RANGE * HEARTBEAT_RANGE + 1
    jr nc,.outOfRange
    ld hl,wHeartbeatFrame
    ld a,[hl]
    and a
    jr z,.first
    inc [hl]
    cp c
    jr nc,.first
    cp 10 ; second beat about 167 ms after the first (approved sample ~160 ms)
    jp z,HeartbeatSecond
    ret
.first:
    ld [hl],1
    jp HeartbeatFirst
.outOfRange:
    ld a,[wHeartbeatFrame]
    and a
    jp nz,ResetHeartbeatRange
    ret


DrawCrystalBanked:
    xor a
    ld [wCrystalPulseDirty],a
    ld [wCrystalSprites],a
    ld a,[wHasCrystal]
    and a
    ret z
    ld a,[wGhostMode]
    and a
    ret z
    ld a,[wState]
    cp ST_EXPLORE
    jr z,.active
    cp ST_CHASE
    jr z,.active
    cp ST_HIDE
    ret nz
.active:
    xor a
    ld [wCrystalAllMask],a
    ld [wCrystalBrightMask],a
    ld a,[wCrystalHalf]
    and a
    jr z,.second
    ld a,[wCrystalDim]
    ld b,a
    ld a,[wEnemy]
    call CrystalCollectMask
.second:
    ld a,[wGhostCount]
    cp 2
    jr nz,.paint
    ld a,[wGhostMode2]
    and a
    jr z,.paint
    ld a,[wCrystalHalf2]
    and a
    jr z,.paint
    ld a,[wCrystalDim2]
    ld b,a
    ld a,[wEnemy2]
    call CrystalCollectMask
.paint:
    ; OR-composite bright phases: a quadrant is bright if EITHER ghost
    ; lights it, dim only if both active signals are dim, unlit otherwise.
    ld a,[wCrystalAllMask]
    ld b,a
    ld a,[wCrystalBrightMask]
    ld c,a
    FOR I,4
        ld a,[DemoCrystalTiles+I]
        srl b
        jr nc,.store{d:I}
        ld a,[DemoCrystalTiles+8+I]
        bit 0,c
        jr z,.store{d:I}
        ld a,[DemoCrystalTiles+4+I]
.store{d:I}:
        ld [wCrystalSprites+I],a
        srl c
    ENDR
    ret

; A=cell, B=dim. Combine masks without coupling either ghost's phase.
CrystalCollectMask:
    push bc
    call CrystalMaskForEnemy
    ld a,c
    pop bc
    ld c,a
    ld hl,wCrystalAllMask
    or [hl]
    ld [hli],a
    ld a,b
    and a
    ret nz
    ld a,[hl]
    or c
    ld [hl],a
    ret

CrystalMaskForEnemy:
    ld c,a
    ld a,[wLocation]
    ld b,a
    ld a,c
    cp b
    jr nz,.direction
    ld c,%1111 ; same room: warn in every quadrant rather than inventing a bearing
    ret
.direction:
    ; Find the world bearing, then rotate it into the player’s view.
    call CrystalCoordinates
    ld a,[hli]
    ld d,a
    ld e,[hl]
    ld a,b
    call CrystalCoordinates
    ld a,[hli]
    ld b,a
    ld c,[hl]
    ld a,d
    ld d,0
    cp b
    jr z,.vertical
    inc d ; west
    jr c,.vertical
    inc d ; east
.vertical:
    ld a,e
    cp c
    jr z,.bearing
    ld a,d
    jr c,.north
    add 3 ; south has one more row of directions
.north:
    add 3
    ld d,a
.bearing:
    ld a,[wFacing]
    ld c,a
    add a
    add a
    add a
    add c ; nine bearings per facing
    add d
    ld hl,DemoCrystalMasks
    call OffsetHL
    ld c,[hl]
    ret

; A=squared distance; returns A=orb half-period, D=heartbeat period, B=distance.
CrystalBandForDistance:
    ld b,a
    ld hl,CrystalPulseBands
.next:
    ld a,[hli]
    and a
    ret z
    ld c,a
    ld a,[hli]
    ld d,a
    ld a,b
    cp [hl]
    inc hl
    jr nc,.next
    ld a,c
    ret
CrystalPulseBands:
    ; Crystal half-cycle, original heartbeat period, squared upper bound.
    db CRYSTAL_CLOSEST_FRAMES,28,4, 24,36,9, 34,44,16, 54,54,25, 64,64,36
    db 76,76,49, 90,90,64, 108,108,81, 128,128,100, 0

POPS

CrystalSpritePositions:
    db CRYSTAL_Y+16,CRYSTAL_X+8,0,0
    db CRYSTAL_Y+16,CRYSTAL_X+16,0,0
    db CRYSTAL_Y+24,CRYSTAL_X+8,0,0
    db CRYSTAL_Y+24,CRYSTAL_X+16,0,0

; Commit both sprite overlays at the same VBlank as the background swap.
CommitSceneSprites:
    call CommitCrystal
    push af
    call CommitSpirit
    pop bc
    or b
    ld b,a
    ld a,[wFloorRendering]
    and a
    jr nz,.floor
    FOR I,5
        ld [OAM_BASE+40+4*I],a
    ENDR
    ld a,b
    ret
.floor:
    ld hl,wFloorOAM
    ld de,OAM_BASE+40
    REPT 20
        ld a,[hli]
        ld [de],a
        inc de
    ENDR
    ld a,LCDCF_OBJON
    ret

CommitCrystalPulse:
    ld a,[wCrystalOAMDirty]
    and a
    ret z
    xor a
    ld [wCrystalOAMDirty],a
    ; OAM is writable during this VBlank; the visible scene's OBJ enable
    ; flag and the other sprites (ghost/map) remain unchanged.
    jp CommitCrystal

CommitCrystal:
    ld a,[wCrystalSprites]
    and a
    jr z,.hidden
    ld hl,wCrystalSprites
    FOR I,4
        ld a,[hli]
        ld [OAM_BASE+4*I+2],a
    ENDR
    ld a,LCDCF_OBJON
    ret
.hidden:
    ld a,DEMO_TRANSPARENT_TILE
    FOR I,4
        ld [OAM_BASE+4*I+2],a
    ENDR
    xor a
    ret

CommitSpirit:
    ld a,[wSpiritActive]
    ld b,a
    ld a,[wSpiritDepth]
    and a
    jr z,.copy ; always clear real OAM when there is no ghost, even after retry
    cp b
    jr z,.enable
.copy:
    ld [wSpiritActive],a
    ; Each pose is six OAM entries (24 bytes): 8×index + 16×index.
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    ld de,DemoSpiritSprites
    add hl,de
    ld de,OAM_BASE+16
    REPT 24
        ld a,[hli]
        ld [de],a
        inc de
    ENDR
    ld a,[wSpiritDepth]
.enable:
    and a
    ret z
    ld a,LCDCF_OBJON
    ret

; A = cell. Z if either active ghost occupies it.
GhostAtCell:
    push bc
    ld b,a
    ld a,[wGhostMode]
    and a
    jr z,.second
    ld a,[wEnemy]
    cp b
    jr z,.out
.second:
    ld a,[wGhostCount]
    cp 2
    jr nz,.no
    ld a,[wGhostMode2]
    and a
    jr z,.no
    ld a,[wEnemy2]
    cp b
    jr .out
.no:
    or 1
.out:
    pop bc
    ret

TextPointer:
    ld a,[wState]
    cp ST_TITLE
    jr nz,.notTitle
    ld hl,DemoTextTitle
    ld b,BANK(DemoTextTitle)
    ld a,[wTitleMessage]
    and a
    jr z,.selectBank
    ld hl,DemoTextTitleNoSave
    ld b,BANK(DemoTextTitleNoSave)
    jr .selectBank
.notTitle:
    ld a, [wPaused]
    and a
    ld hl, DemoTextPaused
    ret nz
    ld a, [wState]
    cp ST_CLEAR
    jr z,.clear
    cp ST_HIDE
    ld hl,DemoTextHidden
    ret z
    cp ST_INTRO
    jr z, .intro
    cp ST_CAUGHT
    jr nz,.notCaught
    ld hl,DemoTextCaughtWait
    ld a,[wCaughtWait]
    and a
    ret nz
    ld hl,DemoTextCaught
    ld a,[wUseExistingSave]
    and a
    ret nz
    ld hl,DemoTextCaughtNoSave
    ld b,BANK(DemoTextCaughtNoSave)
    jr .selectBank
.notCaught:
    ld a, [wMenu]
    and a
    jr z, .hint
    call MenuDefinition
    push hl
    ld de,11
    add hl,de
    ld a,[hl]
    ld [MBC5_ROM_BANK_LO],a
    pop hl
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret
.selectBank:
    ld a,b
    ld [MBC5_ROM_BANK_LO],a
    ret
.hint:
    ld hl,wHint
    ld a,[hli]
    ld h,[hl]
    ld l,a
    or h
    jr z,.arrival
    ld a,[wHintBank]
    ld [MBC5_ROM_BANK_LO],a
    ret
.arrival:
    ld a, [wShowArrival]
    and a
    ld hl, DemoTextIdle
    ret z
    ld a, 2
    ld [MBC5_ROM_BANK_LO],a
    ld a, [wLocation]
    add a
    ld hl, MapArrivalPanels
    call OffsetHL
    ld a, [hli]
    ld h, [hl]
    ld l, a
    ret

.intro:
    ld hl,IntroPanels
    jr .storyPage
.clear:
    ld hl,EndingPanels
.storyPage:
StoryPageWord:
    ld a,[wIntroPage]
    add a
    call OffsetHL
    ld a,[hli]
    ld h,[hl]
    ld l,a
    ret

; Only the caption advances. The prologue does not alter the player's pose.
IntroPanels:
    dw DemoTextIntroWake,DemoTextIntroHost,DemoTextIntroThreat,DemoTextIntroReturn,DemoTextIntroCrystal,DemoTextIntroMap
DEF INTRO_PAGE_COUNT EQU (@ - IntroPanels) / 2
PUSHS
SECTION "Ending tables", ROMX, BANK[1]
EndingPanels:
    dw DemoTextEndingDark,DemoTextEndingWake,DemoTextEndingNurse,DemoTextEndingWait
    dw DemoTextEndingDoctor,DemoTextEndingArrest,DemoTextEndingObserve,DemoTextEndingNotice
    dw DemoTextEndingLantern,DemoTextClear
DEF ENDING_PAGE_COUNT EQU (@ - EndingPanels) / 2
EndingViews:
    dw DEMO_BASE_VIEW_COUNT+1,DEMO_BASE_VIEW_COUNT+2,DEMO_BASE_VIEW_COUNT+3,DEMO_BASE_VIEW_COUNT+2
    dw DEMO_DOCTOR_VIEW,DEMO_DOCTOR_VIEW,DEMO_DOCTOR_VIEW,DEMO_BASE_VIEW_COUNT+2
    dw DEMO_LANTERN_ENDING_VIEW,DEMO_LANTERN_ENDING_VIEW
ASSERT (@ - EndingViews) / 2 == ENDING_PAGE_COUNT
SECTION "Ending advance", ROM0
AdvanceEnding:
    ; A/B advance only after the current illustration and caption are
    ; committed. START/SELECT and direction keys never interrupt the story.
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    ld a,[wDirty]
    and a
    ret nz
    ld a,[wJoyPressed]
    and PAD_A|PAD_B
    ret z
    ld hl,wIntroPage
    ld a,[hl]
    cp ENDING_PAGE_COUNT-1
    ret nc
    inc [hl]
    jp Refresh
POPS

CopyRAM:
    ld a, [hli]
    ld [de], a
    inc de
    dec bc
    ld a, b
    or c
    jr nz, CopyRAM
    ret

; Decode a bounded chunk in the visible period, overlapping the
; VBlank upload. The decoder never touches VRAM or modifies shared tiles.
DecodeArtChunk:
    ld a,[wUploadLeft]
    and a
    ret z
    ld a,[wDecodeDone]
    and a
    ret nz
    ld a,200
    ld [wDecodeBudget],a
    ld a,[wUploadBank]
    ld [MBC5_ROM_BANK_LO],a
    ld a,[wDecodeSource]
    ld l,a
    ld a,[wDecodeSource+1]
    ld h,a
    ld a,[wDecodeDest]
    ld e,a
    ld a,[wDecodeDest+1]
    ld d,a
.next:
    ld a,[hli]
    and a
    jr z,.done
    cp 127
    jr z,.dictionary
    bit 7,a
    jr nz,.match
    ld b,a
    ld c,a
.literalLoop:
    ld a,[hli]
    ld [de],a
    inc de
    dec b
    jr nz,.literalLoop
    jr .charged
.match:
    and $7f
    add 3
    ld b,a
    ld c,a
    ld a,[hli] ; distance
    push hl
    ld l,a
    ld a,e
    sub l
    ld l,a
    ld a,d
    sbc 0
    ld h,a
.matchLoop:
    ld a,[hli]
    ld [de],a
    inc de
    dec b
    jr nz,.matchLoop
    pop hl
    jr .charged
.dictionary:
    ; A shared private tile is a bank/address reference. Copy its
    ; sixteen bytes and restore the view's stream bank before decoding
    ; the next token. The destination remains the same WRAM buffer.
    ld a,[hli]
    ld b,a
    ld a,[hli]
    ld c,a
    ld a,[hli]
    push hl
    ld h,a
    ld l,c
    ld a,b
    ld [MBC5_ROM_BANK_LO],a
    ld b,16
.dictLoop:
    ld a,[hli]
    ld [de],a
    inc de
    dec b
    jr nz,.dictLoop
    pop hl
    ld a,[wUploadBank]
    ld [MBC5_ROM_BANK_LO],a
    ld c,16
.charged:
    ld a,[wDecodeBudget]
    sub c
    ld [wDecodeBudget],a
    jr c,.save
    jr nz,.next
    jr .save
.done:
    ld a,[wPopupBank]
    and a
    jr z,.allDone
    ld [wUploadBank],a
    xor a
    ld [wPopupBank],a
    ld a,[wPopupSource]
    ld l,a
    ld a,[wPopupSource+1]
    ld h,a
    ld a,[wPopupOutside]
    swap a
    ld b,a
    and $f0
    ld e,a
    ld a,b
    and $0f
    add HIGH(wDecodedArt)
    ld d,a
    jr .save
.allDone:
    ld a,1
    ld [wDecodeDone],a
.save:
    ld a,l
    ld [wDecodeSource],a
    ld a,h
    ld [wDecodeSource+1],a
    ld a,e
    ld [wDecodeDest],a
    ld a,d
    ld [wDecodeDest+1],a
    ; wDecodedArt starts at C800; complete tiles = (destination-base)/16.
    sub HIGH(wDecodedArt)
    swap a
    ld b,a
    ld a,e
    swap a
    and $0f
    or b
    ld c,a
    ld a,[wPopupBank]
    and a
    ld a,c
    jr z,.readyCount
    ld a,[wPopupOutside]
    cp c
    jr c,.readyCount
    ld a,c
.readyCount:
    ld [wDecodedTiles],a
    ld a,1
    ld [MBC5_ROM_BANK_LO],a
    ret

; Stream private tiles into the inactive addressing window and the
; composition into the inactive map. Shared text tiles never change.
UploadArt:
    ld a,[wRuntimePending]
    and a
    jr z,.normalBudget
    ld b,8
    jr .maximum
.normalBudget:
    ; Leave time for the three tilemap rows on a combined VBlank.
    ; Once those rows are done, the remaining VBlanks only stream art.
    ld b,3
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS+1
    jr nz,.maximum
    ld b,8
.maximum:
    ld a,[wUploadLeft]
    and a
    ret z
    cp b
    jr c,.count
    ld a,b
.count:
    ld b,a
    ld a,[wUploadedTiles]
    ld c,a
    ld a,[wDecodedTiles]
    sub c
    ret z
    cp b
    jr nc,.available
    ld b,a
.available:
    ld a,c
    add b
    ld [wUploadedTiles],a
    ld hl,wUploadLeft
    ld a,[hl]
    sub b
    ld [hl],a
    ld a,[wUploadSource]
    ld l,a
    ld a,[wUploadSource+1]
    ld h,a
    ld a,[wUploadDest]
    ld e,a
    ld a,[wUploadDest+1]
    ld d,a
.tile:
    REPT 16
        ld a,[hli]
        ld [de],a
        inc de
    ENDR
    dec b
    jr nz,.tile
    ld a,l
    ld [wUploadSource],a
    ld a,h
    ld [wUploadSource+1],a
    ld a,e
    ld [wUploadDest],a
    ld a,d
    ld [wUploadDest+1],a
    ret

DrawStep:
    ld a,[wRuntimePending]
    and a
    jp nz,UploadArt
    ld a,[wDrawRow]
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    jp z,CommitCrystalPulse
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS+1
    jr z,.finishArt
    call UploadArt
    ld a,[wDrawRow]
    ld b,a
    ld de,DEMO_ROW_WIDTH
    ld hl,wImage
    and a
    jr z,.sourceReady
.sourceLoop:
    add hl,de
    dec a
    jr nz,.sourceLoop
.sourceReady:
    push hl
    ld h,0
    ld l,b
    REPT 5
        add hl,hl
    ENDR
    ld a,[wBgSelect]
    xor LCDCF_BG9C00
    srl a
    add $98
    add h
    ld d,a
    ld e,l
    pop hl
    ld b,3
    call CopyRows
    ld hl,wDrawRow
    ld a,[hl]
    add 3
    ld [hl],a
    cp DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ret nz
    inc [hl]
    ret
.finishArt:
    ld a,[wUploadLeft]
    and a
    jp nz,UploadArt
    ; Swap the tilemap and commit OAM in a fresh VBlank. No tile uploads
    ; or row copies can take time from the final sprite writes.
    ld hl,wBgSelect
    ld a,[hl]
    xor LCDCF_BG9C00
    ld [hl],a
    call CommitSceneSprites ; returns the combined sprite-enable flag
    ld hl,wBgSelect
    or [hl]
    ld hl,wImageTileMode
    or [hl]
    or DEMO_DMG_LCD
    ldh [rLCDC],a
    ; Publish the active view and completion flag only after the actual
    ; LCD tilemap swap. No observer can mistake pending art for the screen.
    ld a,[wViewPending]
    ld [wViewActive],a
    ld a,[wViewPending+1]
    ld [wViewActive+1],a
    ld a,DEMO_VIEW_ROWS+DEMO_TEXT_ROWS
    ld [wDrawRow],a
    ret

CopyRows:
    REPT DEMO_ROW_WIDTH
        ld a, [hli]
        ld [de], a
        inc de
    ENDR
    ld a, e
    add 32-DEMO_ROW_WIDTH
    ld e, a
    jr nc, .nextRow
    inc d
.nextRow:
    dec b
    jp nz, CopyRows
    ret

; Dynamic room target selection; same record for inspection and tool use.
RoomTargetMenu:
    ld a,[wLocation]
    ld hl,MapLocationTargets
    call OffsetHL
    ld a,[hl]
    cp MENU_INSPECT_15
    jr nz,.matchShelf
    ld a,[wBolt]
    and a
    ld a,MENU_LANTERN_CLOSED
    ret z
    ld a,MENU_INSPECT_15
    ret
.matchShelf:
    cp MENU_INSPECT_4
    ret nz
    call CheckMatchShelf
    ld a,MENU_MATCH_COVERED
    ret z
    ld a,MENU_INSPECT_4
    ret


INCLUDE "runtime-render.inc"
INCLUDE "runtime-route.inc"

INCLUDE "prototype.inc"

INCLUDE "hub-music.inc"

; Keep short fixed-bank lookups between the diary metadata and header.
SECTION "Refuge lookups", ROM0[$006d]
FacingLockedRefuge:
    call PoseIndex
    ld de,MapNeighbors
    add hl,de
    ld a,[hl]
    ; Fall through; $ff cannot match any refuge.

LockedRefugeMask:
    push bc
    push hl
    ld c,a
    ld a,[wMapRegion]
    and a
    jr z,.open
    dec a
    ld b,a
    ld hl,DemoRefugeCells
    call OffsetHL
    ld a,[hl]
    cp c
    jr z,.first
    REPT 4
        inc hl
    ENDR
    ld a,[hl]
    cp c
    jr nz,.open
    ld hl,RefugeRoomMasks+4
    jr .mask
.first:
    ld hl,RefugeRoomMasks
.mask:
    ld a,b
    call OffsetHL
    ld c,[hl]
    ld a,[wClosetOpened]
    cpl
    and c
    jr .done
.open:
    xor a
.done:
    pop hl
    pop bc
    ret
RefugeRoomMasks:
    db 1,2,4,8,16,32,64,128
ASSERT @ <= $0100
