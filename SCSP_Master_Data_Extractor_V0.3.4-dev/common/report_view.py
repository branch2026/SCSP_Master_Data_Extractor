"""Display-only Chinese summary; original report JSON is untouched."""
def format_report(report):
    fields = [('游戏版本','game_version'),('资源版本','resource_version'),('资源索引','index_entries'),('本地化数据表','localize_tables'),('本地化文本','localize_texts'),('歌曲身份','identity_records'),('官方歌曲信息','localized_songs'),('RUNWAY 记录','runway_records'),('RUNWAY 音频匹配','runway_audio_matches'),('RUNWAY 原歌曲关联','runway_song_links'),('RUNWAY 封面候选','runway_cover_candidates')]
    lines = ['—— 提取结果摘要 ——']
    for label,key in fields:
        v = report.get(key,'未解析')
        lines.append(f'{label}：{v:,}' if isinstance(v,int) else f'{label}：{v}')
    lines.append('未匹配歌曲：'+('、'.join(report.get('unmatched',[])) or '无'))
    if report.get('runway_error'):
        lines.append('RUNWAY 未解析原因：'+report['runway_error'])
    if report.get('master_error'):
        lines.append('主数据完整解析未通过原因：'+report['master_error'])
    if 'headwear_icons' in report:
        icons=report['headwear_icons']
        lines.append(f"头饰代用封面：{icons.get('mapped',0):,} 条已关联 / {icons.get('unmapped',0):,} 条未关联（关联发型图标，非独立原图）")
    if 'formations_status' in report: lines.append('编队配置状态：'+report['formations_status'])
    if 'formation_error' in report: lines.append('编队 ZIP 校验失败：'+report['formation_error'])
    lines.extend(['主数据状态：'+report.get('master_status','有限解析'),f"主数据：{report.get('master_tables',0):,} 表 / {report.get('master_records',0):,} 记录 / {report.get('master_bytes',0):,} 字节",f"未解决人物/装扮资源关联：{report.get('unresolved_count','未研究')}",'状态：'+report['status'], '解析范围：'+report.get('master_scope','有限解析')+'；资源为索引候选。', '完整机器可读报告见 extraction-report.json。'])
    return '\n'.join(lines)
