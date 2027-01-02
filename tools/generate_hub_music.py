#!/usr/bin/env python3
"""Two-voice mother-house, title and ending scores for native DMG playback."""
import argparse
import json
from itertools import groupby
from array import array
from math import exp, pi, sin
from pathlib import Path
import sys
import wave

# Rentaro Taki, 1901. Original melody only (no third-party accompaniment).
# Reference: https://imslp.org/wiki/K%C5%8Dj%C5%8D_no_Tsuki_(Taki,_Rentar%C5%8D)
BEAT = 2 / 3  # 90 BPM
RATE = 44100
DMG_FPS = 4194304 / 70224
LEAD = .104
BED = .215
# Keep the approved accompaniment at exactly the same gain when changing the lead.
MIX_GAIN = 1.8650755189129948
a = [(69,.5),(69,.5),(74,.5),(76,.5),(77,.5),(76,.5),(74,1)]
z = [(70,.5),(67,.5),(69,.75),(69,.25),(62,1),(None,1)]
BARS = [a,[(70,.5),(70,.5),(69,.5),(68,.5),(69,1),(None,1)],a,z,
        [(65,.5),(65,.5),(64,.5),(62,.5),(70,.75),(70,.25),(69,1)],
        [(67,.5),(69,.5),(70,.75),(70,.25),(69,1),(None,1)],a,z]
BASS = [
    [(47,0,1.8),(54,2.25,1.42)], [(54,0,1.65),(49,2.5,.95)],
    [(47,0,1.78),(54,2.25,1.37)], [(54,0,1.55),(47,2.05,1.65)],
    [(43,0,1.75),(50,2.25,1.3)], [(54,0,1.65),(49,2.25,1.30)],
    [(47,0,1.8),(54,2.25,1.40)], [(54,0,1.55),(47,2.05,1.65)],
]
LOOP = 4 * len(BARS)


def parts():
    lead, bed = [], []
    for bar, events in enumerate(BARS):
        pos = 4 * bar
        for note, dur in events:
            if note is not None:
                lead.append((note-3,pos,dur*.81))  # return to B minor
            pos += dur
        assert pos == 4*(bar+1)
    for bar, events in enumerate(BASS):
        bed.extend((note,4*bar+start,dur) for note,start,dur in events)
    return lead, bed


# Title: Rentaro Taki, Urami (1903). Opening eight bars of the 1910
# first edition (see docs/music-sources.md), as arranged for the approved
# MIDI preview. One loop, including the tonic return on the next pass.
TITLE_BEAT = .625 / 2  # one eighth note, quarter = 96 BPM
TITLE_MELODY = [
    [(74,4.5),(77,.5),(81,1)],
    [(82,5),(None,1)],
    [(74,4.5),(77,.5),(81,1)],
    [(82,5),(None,1)],
    [(86,3),(82,1.5),(81,.5),(82,1)],
    [(76,3),(79,1.5),(77,.5),(76,1)],
    [(74,3),(76,1.5),(74,.5),(76,1)],
    [(81,6)],
]
TITLE_HARMONY = [
    (38,[53,57,62]),(34,[53,58,62]),
    (38,[53,57,62]),(34,[53,58,62]),
    (31,[55,58,62]),(31,[55,57,61]),
    (34,[55,58,62]),(33,[52,57,61]),
]
TITLE_LOOP = 6 * len(TITLE_MELODY)


def title_parts():
    lead, bass = [], []
    for bar, events in enumerate(TITLE_MELODY):
        pos = bar*6
        for note, dur in events:
            if note is not None:
                # The lower octave of the MIDI melody is less piercing on
                # the DMG pulse. Short gaps separate the marked attacks.
                lead.append((note-12,pos,dur*.94))
            pos += dur
        assert pos == (bar+1)*6
    for bar,(root,chord) in enumerate(TITLE_HARMONY):
        pos=bar*6
        # Only one note can be played on CH2 at once. Arpeggiate the
        # MIDI accompaniment rather than trying to play simultaneous tones.
        bass.append((root+12,pos,.87))
        if bar == 7:
            for i,n in enumerate([chord[2],chord[1],chord[0],chord[2]-12,chord[1]-12],1):
                bass.append((n,pos+i,.85))
        else:
            for i,n in enumerate(chord,1):
                bass.append((n,pos+i,(1.8 if i==3 else .87)))
    return lead,bass


# Ending: Oborozukiyo (1914), exact event data from the approved MIDI,
# transcribed from Hiroshima University Library ID 4078, scan P007.
# The original 48-quarter melody remains in its original register.
ENDING_DATA = json.loads((Path(__file__).resolve().parents[1] /
                          'assets/ending_music.json').read_text())
ENDING_BEAT = 60 / ENDING_DATA['tempo_bpm']
ENDING_PPQ = ENDING_DATA['ticks_per_quarter']
ENDING_LOOP = ENDING_DATA['length_ticks'] / ENDING_PPQ


def ending_parts():
    ppq = ENDING_PPQ
    lead = [(note, start/ppq, dur/ppq)
            for note,start,dur,_ in ENDING_DATA['melody']]
    # CH2 can play only one note at a time. Preserve the approved
    # accompaniment's order: trim overlaps at the next attack, and
    # arpeggiate the two simultaneous pairs instead of dropping a pitch.
    groups = [list(g) for _,g in groupby(
        ENDING_DATA['accompaniment'],key=lambda n:n[1])]
    bass=[]
    for i,g in enumerate(groups):
        start = g[0][1]
        limit = groups[i+1][0][1] if i+1<len(groups) else ENDING_DATA['length_ticks']
        available = min(limit-start, max(n[2] for n in g))
        for j,(note,_,dur,_) in enumerate(g):
            on = start + round(j*available/len(g))
            off = min(start+round((j+1)*available/len(g)),start+dur,limit)
            if off>on:
                # Very low roots are lifted an octave on the DMG speaker.
                bass.append((note+12 if note<48 else note,on/ppq,(off-on)/ppq))
    assert len(lead)==61 and len(bass)==51
    return lead,bass


def timed_rows(notes, beat=BEAT, loop=LOOP):
    last = 0
    for n, start, dur in notes:
        on, off = (round(t*beat*DMG_FPS) for t in (start,start+dur))
        if on > last:
            yield (on-last,0,255)
        pitch = 2048-round(131072/(440*2**((n-69)/12)))
        assert 0 <= pitch <= 2047
        yield (off-on,pitch&255,128|(pitch>>8))
        last = off
    end = round(loop*beat*DMG_FPS)
    if last < end:
        yield (end-last,0,255)


def write_asm(path):
    out=['; Generated by generate_hub_music.py.','SECTION "Hub music score", ROMX']
    for label, notes in zip(('HubLeadScore','HubBassScore'),parts()):
        rows=list(timed_rows(notes))
        assert all(0<dur<256 for dur,_,_ in rows)
        out.extend([label+':',*(f'    db {t}, ${lo:02x}, ${hi:02x}' for t,lo,hi in rows),'    db 0'])
    for label, notes in zip(('TitleLeadScore','TitleBassScore'),title_parts()):
        rows=list(timed_rows(notes,TITLE_BEAT,TITLE_LOOP))
        assert all(0<dur<256 for dur,_,_ in rows)
        assert sum(dur for dur,_,_ in rows)==round(TITLE_LOOP*TITLE_BEAT*DMG_FPS)
        out.extend([label+':',*(f'    db {t}, ${lo:02x}, ${hi:02x}' for t,lo,hi in rows),'    db 0'])
    for label, notes in zip(('EndingLeadScore','EndingBassScore'),ending_parts()):
        rows=list(timed_rows(notes,ENDING_BEAT,ENDING_LOOP))
        assert all(0<dur<256 for dur,_,_ in rows)
        assert sum(dur for dur,_,_ in rows)==round(ENDING_LOOP*ENDING_BEAT*DMG_FPS)
        out.extend([label+':',*(f'    db {t}, ${lo:02x}, ${hi:02x}' for t,lo,hi in rows),'    db 0'])
    path.write_text('\n'.join(out)+'\n')


def stem(notes, soft, length):
    result=[0.0]*length
    weights=(.88,.38,.11) if soft else (1,.11,.036)
    attack,release,decay=(.037,.15,2.9) if soft else (.009,.085,6.2)
    for note,start,dur in notes:
        begin=round(start*BEAT*RATE)
        audible=dur*BEAT
        count=min(length-begin,round(audible*RATE))
        step=2*pi*440*2**((note-69)/12)/RATE
        for i in range(count):
            t=i/RATE
            phi=i*step
            body=sum(w*sin((j+1)*phi) for j,w in enumerate(weights) if w)
            rise=sin(pi/2*min(1,t/attack))**2
            fall=sin(pi/2*min(1,max(0,(audible-t)/release)))**2
            envelope=(.38+.62*exp(-decay*t)) if soft else (.21+.79*exp(-decay*t))
            result[begin+i]+=body*rise*fall*envelope
    return result


def write_wave(path):
    length=round(LOOP*BEAT*RATE)
    lead,bass=parts()
    mel,acc=stem(lead,False,length),stem(bass,True,length)
    pcm=array('h',(round((LEAD*m+BED*b)*MIX_GAIN*32767) for m,b in zip(mel,acc)))
    assert pcm[0]==pcm[-1]==0
    if sys.byteorder!='little':
        pcm.byteswap()
    with wave.open(str(path),'wb') as wav:
        wav.setparams((1,2,RATE,length,'NONE','not compressed'))
        wav.writeframes(pcm.tobytes())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind',choices=('asm','wave'))
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    (write_asm if args.kind=='asm' else write_wave)(args.output)
