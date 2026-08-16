from pathlib import Path
p = Path(r'j:\mp3\cgi\viewmp3\viewmp3.all.new.cgi')
text = p.read_text(encoding='utf-8')
lines = text.splitlines(True)
# Replace line 416 (0-based index 415)
lines[415] = "    print '  document.getElementById(\\'lyricsText\\').innerHTML = track.lyrics || \\'<span style=\"color:#666;\">歌詞はありません</span>\\';' . \"\\n\";\n"
p.write_text(''.join(lines), encoding='utf-8')
