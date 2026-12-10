"""Acquire exactly two indexed raw assets; no login, redirects, or game writes.
Adapted from SCSP Music Player V0.4.2.5.1-dev target_download.py,
music_index.py and scsp_download.py (GPL-3.0). See SOURCE_NOTES.md.
"""
import hashlib, http.client, json, os, re, stat, time, urllib.error
from collections import deque
from pathlib import Path
from .codec import real_name, decode_asset
from .download_transport import create_transport

CDN = 'https://asset.imassc.song4.prism.bn765.com/r'
NAMES = ('masterdata.bytes', 'localizetext.bytes')
MAX_FILE = 128 * 1024 * 1024
GAME_ROOT = Path.home() / 'AppData/LocalLow/BNE/imasscprism'


def checked_path(path):
    p = Path(os.path.abspath(path))
    for part in (p, *p.parents):
        try: s = part.lstat()
        except FileNotFoundError: continue
        if stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 0x400:
            raise ValueError('拒绝符号链接或重解析路径：' + str(part))
    return p


def load_plan(index_path):
    raw_index = Path(index_path).read_bytes()
    index = json.loads(raw_index.decode('utf-8-sig'))
    if index.get('schema') != 1 or not isinstance(index.get('entries'), list) or not all(isinstance(index.get(k), str) and index[k] for k in ('game_version','resource_version')):
        raise ValueError('不支持的资源索引格式')
    entries = []
    for name in NAMES:
        found = [e for e in index['entries'] if e.get('id') == 'root/raw/' + name]
        if len(found) != 1: raise ValueError('缺少唯一索引记录：' + name)
        e = found[0]
        if e.get('name') != name or e.get('resource_type') != 66:
            raise ValueError('主数据名称或资源类型不受支持：' + name)
        for k in ('checksum','seed','label_crc','size'):
            if type(e.get(k)) is not int or not 0 <= e[k] < 2**64: raise ValueError('无效索引字段：'+k)
        if not 0 < e['size'] <= MAX_FILE: raise ValueError('资源大小超限')
        if not isinstance(e.get('file'),str) or not re.fullmatch(r'[A-Z2-7]{26}',e['file']) or real_name(e)!=e['file']:
            raise ValueError('索引文件标识不符：'+name)
        if e.get('sha256') and (not isinstance(e['sha256'],str) or not re.fullmatch(r'[0-9a-fA-F]{64}',e['sha256'])): raise ValueError('无效 SHA256')
        entries.append(e)
    if entries[0]['file']==entries[1]['file']: raise ValueError('主数据文件标识冲突')
    return dict(game_version=index['game_version'], resource_version=index['resource_version'], entries=entries, index_sha256=hashlib.sha256(raw_index).hexdigest())


def check_destination(dest, index_path):
    dest = checked_path(dest)
    if dest == dest.parent: raise ValueError('请选择专用子目录')
    protected = [GAME_ROOT.resolve(), Path(index_path).resolve()]
    for p in protected:
        if dest == p or dest.is_relative_to(p) or p.is_relative_to(dest): raise ValueError('保存目录不得与游戏、来源或索引路径重叠')
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())): raise ValueError('请选择新建或空的保存目录')
    return dest


def validate(e, data):
    if len(data)!=e['size']: raise ValueError('文件大小不符：'+e['name'])
    digest=hashlib.sha256(data).hexdigest()
    if e.get('sha256') and digest!=e['sha256'].lower(): raise ValueError('SHA256 不符：'+e['name'])
    # Type 66 has no clear-text header. Validate decoded frame; preserve original bytes.
    decoded=decode_asset(e,data)
    return dict(name=e['name'],file=e['file'],raw_bytes=len(data),raw_sha256=digest,decoded_bytes=len(decoded),decoded_sha256=hashlib.sha256(decoded).hexdigest(),expected_sha256=e.get('sha256'),integrity='size + index identifier + decode validation' + (' + expected SHA256' if e.get('sha256') else '; no authoritative content hash'))


def fetch(e, transport, progress, log, sleep=time.sleep):
    """Adapt Music Player target_download.stream_publish for encrypted type 66.
    Buffer bounded raw bytes in memory; no intermediate disk files.
    Progress callback receives received bytes, bytes/sec, and state.
    """
    key=e['file']; name=e['name']; size=e['size']; url=f'{CDN}/{key[:2]}/{key}'
    for attempt in range(3):
        data=bytearray(); n=0; start=time.monotonic(); samples=deque([(start,0)]); last=start-1
        progress(0,0,'获取中')
        log(f'{name}：尝试 {attempt+1}/3，GET {url}')
        try:
            with transport.open(url,timeout=20) as response:
                code=response.getcode();log(f'{name}：HTTP {code}')
                if code!=200:raise ValueError(f'HTTP {code}：服务器未返回完整文件')
                reader=getattr(response,'read1',None) or response.read
                while True:
                    chunk=reader(min(128*1024,size+1-n))
                    if not chunk:break
                    n+=len(chunk)
                    if n>size:raise ValueError('下载文件超过索引大小')
                    data.extend(chunk)
                    now=time.monotonic();samples.append((now,n))
                    while len(samples)>2 and now-samples[1][0]>=3:samples.popleft()
                    if now-last>=.15 or n==size:
                        then,count=samples[0];progress(n,(n-count)/max(.001,now-then),'获取中');last=now
                if n!=size:raise http.client.IncompleteRead(b'',size-n)
            log(f'{name}：已接收 {n:,}/{size:,} 字节，平均 {n/max(.001,time.monotonic()-start)/1024:.1f} KiB/s')
            # Unlike ACB/PNG, type 66 requires a decoded-frame check, not a clear-text signature.
            progress(n,0,'校验中');raw=bytes(data);record=validate(e,raw)
            return raw,record
        except urllib.error.HTTPError as ex:
            code=ex.code;delay=ex.headers.get('Retry-After','') if ex.headers else '';ex.close()
            log(f'{name}：HTTP {code}，已接收 {n:,}/{size:,} 字节')
            if code not in (408,429,500,502,503,504) or attempt==2:raise ValueError(f'HTTP {code}：{name}') from ex
            if delay and (not delay.isdigit() or int(delay)>30):raise ValueError(f'HTTP {code}：服务器要求稍后重试') from ex
            wait=int(delay) if delay.isdigit() else 2**attempt
            if code==429:wait=max(2,wait)
        except (OSError,http.client.HTTPException) as ex:
            log(f'{name}：{type(ex).__name__}: {ex}；已接收 {n:,}/{size:,} 字节')
            if attempt==2:raise
            wait=2**attempt
        transport.close();progress(0,0,'重试等待');log(f'网络重试 {attempt+1}/2：{name}，{wait} 秒后重新下载');sleep(wait)


def acquire(index_path, destination, log=print, progress=lambda *args:None, transport_factory=create_transport):
    plan=load_plan(index_path);dest=check_destination(destination,index_path)
    index_digest=plan['index_sha256'];total=sum(e['size'] for e in plan['entries']);done=0;results=[];payloads=[]
    log(f"游戏 {plan['game_version']} / 资源 {plan['resource_version']} / 待获取 {total:,} 字节")
    for e in plan['entries']:progress(0,total,e['name'],'等待获取',0,e['size'],0)
    transport=transport_factory(CDN)
    log('下载传输：'+type(transport).__name__+'（沿用系统/环境代理配置；HTTPS 证书校验开启）')
    try:
        for e in plan['entries']:
            name=e['name'];size=e['size'];log('获取 '+name)
            try:
                raw,record=fetch(e,transport,lambda n,speed,state:progress(done+n,total,name,state,n,size,speed),log)
            except Exception:
                progress(done,total,name,'获取失败',0,size,0);raise
            record.update(source=f'{CDN}/{e["file"][:2]}/{e["file"]}');results.append(record);payloads.append(raw);done+=size
            progress(done,total,name,'校验通过（待保存）',size,size,0);log(f'{name}：{size:,} 字节，解码校验通过（保存原始字节）')
    finally:transport.close()
    if hashlib.sha256(Path(index_path).read_bytes()).hexdigest()!=index_digest:raise ValueError('获取期间索引已改变，请重试')
    report=dict(schema=1,mode='cdn',game_version=plan['game_version'],resource_version=plan['resource_version'],index_path=str(Path(index_path).resolve()),index_sha256=index_digest,files=results,status='PASS_RAW_ACQUISITION')
    # Only publish after both validated. Exclusive writes; on failure remove only our files.
    dest=check_destination(dest,index_path);dest.mkdir(parents=True,exist_ok=True);created=[]
    try:
        for name,raw in zip(NAMES,payloads):
            p=checked_path(dest/name)
            with p.open('xb') as f:
                created.append(p)
                f.write(raw)
        p=checked_path(dest/'acquisition-report.json')
        with p.open('xb') as f:
            created.append(p);f.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    except BaseException:
        for p in created:p.unlink(missing_ok=True)
        raise
    log('原始主数据已保存：'+str(dest));return report
