"""Bounded six-field candidate parser; not an official schema."""
import re
import struct

SOURCE = 'masterdata.bytes contiguous six-field records + mlRunway_BgmName + mlMusic_Name + scsp-index.json'
SEMANTICS = 'runway_id, unknown_integer and unknown_flag are inferred or unverified; cover association is candidate, not runtime verified'


def build_runway(index, tables, master, song_ids):
    names = tables['mlRunway_BgmName']
    ids = sorted(names)
    if not ids or ids != list(range(1, len(ids)+1)):
        raise ValueError('RUNWAY 文本 ID 不连续，未知结构')
    lookup = {}
    for e in index['entries']:
        name = e['name'].lower()
        if name.endswith(('.acb', '.png')):
            lookup.setdefault(name, []).append(e)
    def unique(name):
        hits = lookup.get(name, [])
        if len(hits) != 1:
            raise ValueError('资源匹配缺失或不唯一: '+name)
        return hits[0]
    def parse(start):
        pos = start
        rows = []
        group = None
        for rid in ids:
            if pos+21 > len(master) or master[pos] != 6:
                raise ValueError('六字段标记不符')
            i, g, sid, encoded, chars = struct.unpack_from('<iiiii', master, pos+1)
            length = ~encoded
            pos += 21
            if i != rid or not 1 <= length <= 128 or chars != length or pos+length+5 > len(master):
                raise ValueError('记录结构不符')
            audio = master[pos:pos+length].decode('ascii')
            pos += length
            unknown, flag = struct.unpack_from('<iB', master, pos)
            pos += 5
            if group is None: group = g
            if g != group or flag not in (0,1): raise ValueError('组或标志不符')
            if sid == 0:
                if not names[i] or not re.fullmatch(r'bgm_ShinyRunway\d+', audio, re.I):
                    raise ValueError('特殊曲目不符')
                title = names[i]
                cover = 'music_jacket_shinyrunway.png'
            else:
                if not re.fullmatch(r'\d{3}_[A-Za-z0-9]+_runway', audio, re.I) or int(audio[:3]) != sid or song_ids.get(audio[:-7].lower()) != sid:
                    raise ValueError('歌曲身份不符')
                title = names[i] or tables['mlMusic_Name'].get(sid)
                if not title: raise ValueError('歌曲名称缺失')
                cover = f'music_jacket_{sid}.png'
            resource = audio.lower()+'.acb'
            a, c = unique(resource), unique(cover)
            rows.append(dict(record_id=i,runway_id=g,song_id=sid,audio_code=audio,title=title,audio_resource=resource,audio_file=a['file'],audio_bytes=a['size'],cover_candidate=cover,cover_file=c['file'],unknown_integer=unknown,unknown_flag=flag,cover_status='candidate_not_runtime_verified'))
        return pos, rows
    # Search first record marker, require the full contiguous sequence, all text IDs,
    # song identities and index matches. No sample offsets or record count hardcoded.
    candidates = []
    for match in re.finditer(rb'\x06\x01\x00\x00\x00', master):
        try:
            end, rows = parse(match.start())
        except (ValueError, KeyError, struct.error):
            continue
        candidates.append((match.start(), end, rows))
    if len(candidates) != 1:
        raise ValueError(f'RUNWAY 有效候选块数量 {len(candidates)}，拒绝猜测未知布局')
    start, end, rows = candidates[0]
    return dict(game_version=index['game_version'],resource_version=index['resource_version'],source=SOURCE,record_offset=start,record_end=end,field_semantics=SEMANTICS,records=rows)
