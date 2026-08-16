#!perl.exe
##!/usr/bin/perl
use utf8;
use Encode;
use MIME::Base64;
use MP3::Tag;
use JSON::PP;

###############################################
#   viewmp3.cgi
#      V1.0 (2026.5.17)
#                     Copyright(C) CGI-design
###############################################

$script = '';
# Determine script filename dynamically (prefer CGI env vars, fallback to $0)
if ($ENV{'SCRIPT_NAME'} && $ENV{'SCRIPT_NAME'} ne '') {
	$script = $ENV{'SCRIPT_NAME'};
} elsif ($ENV{'REQUEST_URI'} && $ENV{'REQUEST_URI'} ne '') {
	$script = $ENV{'REQUEST_URI'};
} else {
	$script = $0 || '';
}
# Strip query string and directory path, keep only the filename
$script =~ s/\?.*$//;    # remove query
$script =~ s{.*/}{};      # remove any leading path
$base = './viewdata';				#データ保存ディレクトリ
$opfile = "$base/option.txt";

open (IN,"$opfile") || &error("OPEN ERROR");	$opdata = <IN>;		close IN;
if (!$opdata) {
	$pass = &crypt('cgi');
	open (OUT,">$opfile") || &error("OPEN ERROR");
	print OUT "$pass<>フォトビューア<><><>./photo<>./photo<>#688A53,#C0D391<>60";
	close OUT;
}

###　パラメータ取得　###
if ($ENV{'REQUEST_METHOD'} eq "POST") {read(STDIN,$in,$ENV{'CONTENT_LENGTH'});} else {$in = $ENV{'QUERY_STRING'};}
%in = ();
foreach (split(/&/,$in)) {
	($n,$val) = split(/=/, $_, 2);
	$val =~ tr/+/ /;
	$val =~ s/%([a-fA-F0-9][a-fA-F0-9])/chr(hex($1))/eg;
	my $decoded = eval { decode('utf8', $val, Encode::FB_CROAK) };
	if (!defined($decoded) || $@) {
		$@ = '';
		$decoded = $val;
	}
	$val = $decoded;
	$val =~ s/&/&amp;/g;
	$val =~ s/</&lt;/g;
	$val =~ s/>/&gt;/g;
	$val =~ s/"/&quot;/g;
	$val =~ s/\r\n|\r|\n/<br>/g;
	if (defined($in{$n})) {$in{$n} .= "\0$val";} else {$in{$n} = $val;}
}
$mode = $in{'mode'};

open (IN,"$opfile") || &error("OPEN ERROR");
($pass,$title,$home,$bg_img,$savedir,$loaddir,$colors,$img_h) = split(/<>/,<IN>);
close IN;
($bg_color,$title_color) = split(/,/,$colors);

if ($mode eq 'admin') {&admin;} elsif ($mode eq 'album') {&album;} elsif ($mode eq 'play') {&play;} elsif ($mode eq 'stream') {&stream;} else {&main;}

print "</center></body></html>\n";
exit;

###
sub header {
	binmode STDOUT, ":encoding(cp932)";
	print "Content-type: text/html; charset=Shift_JIS\n\n";
	print "<html><head><META HTTP-EQUIV=\"Content-type\" CONTENT=\"text/html; charset=Shift_JIS\">\n";
	print "<title>$title</title><link rel=\"stylesheet\" type=\"text/css\" href=\"$base/style.css\">\n";
	$head = 1;
}

###
sub decode_cp932 {
	my $s = shift;
	return $s if utf8::is_utf8($s);
	my $decoded = eval { decode('cp932', $s, Encode::FB_CROAK) };
	return defined($decoded) ? $decoded : $s;
}

sub js_string {
	my $s = shift // '';
	$s =~ s/\\/\\\\/g;
	$s =~ s/"/\\"/g;
	$s =~ s/\r\n|\r|\n/\\n/g;
	$s =~ s/\t/\\t/g;
	$s =~ s/\f/\\f/g;
	$s =~ s/\b/\\b/g;
	$s =~ s/\x{2028}/\\u2028/g;
	$s =~ s/\x{2029}/\\u2029/g;
	$s =~ s#</script>#<\\/script>#gi;
	$s =~ s/<!--/<\!--/g;
	return $s;
}

###
sub main {
	&header;
	print <<"END";
<style type="text/css">
<!--
img {filter: alpha(opacity=100);}
-->
</style>
</head>
END

	$rel_dir = $in{'dir'} || '';
	$rel_dir =~ s/\\/\//g;
	@parts = grep {$_ ne '' && $_ ne '.'} split('/', $rel_dir);
	@safe_parts = ();
	foreach $part (@parts) {
		if ($part eq '..') {
			pop(@safe_parts) if @safe_parts;
		} else {
			push(@safe_parts,$part);
		}
	}
	$rel_dir = join('/', @safe_parts);
	$rel_dir_raw = $rel_dir ? encode('cp932', $rel_dir) : '';
	$cur_dir = $rel_dir_raw ? "$savedir/$rel_dir_raw" : $savedir;
	$cur_url = $rel_dir ? "$loaddir/$rel_dir" : $loaddir;

	@dirs = (); @mp3files = ();
	if (-d $cur_dir) {
		opendir(PHOTO,$cur_dir) || &error("OPEN ERROR");
		while ($file = readdir PHOTO) {
			next if $file eq '.' || $file eq '..';
			my $display = &decode_cp932($file);
			if (-d "$cur_dir/$file") {
				push(@dirs,$display);
			} elsif (-f "$cur_dir/$file" && $file =~ /\.mp3$/i) {
				push(@mp3files,$display);
			}
		}
		closedir PHOTO;
		@dirs = sort(@dirs);
		@mp3files = sort(@mp3files);
	} else {
		&error("DIRECTORY NOT FOUND");
	}

	print "<body background=\"$bg_img\" bgcolor=\"$bg_color\"><center>\n";
	print "<table width=98%><tr><td width=60 valign=top>";
	if ($home) {print "<a href=\"$home\">HOME</a>";}
	print "</td><td align=center><font color=\"$title_color\" size=\"+1\"><b>$title</b></font></td><td width=60 align=right><a href=\"$script?mode=album\">アルバム表示</a></td></tr></table>\n";

	print "<p><b>フォルダ:</b> " . ($rel_dir ne '' ? $rel_dir : '（ルート）') . "</p>\n";
	print "<table width=98%><tr><td align=left>\n";
	if ($rel_dir ne '') {
		@parent_parts = @safe_parts;
		pop(@parent_parts);
		$parent_dir = join('/', @parent_parts);
		$href = $parent_dir eq '' ? "$script" : "$script?dir=" . &urlencode_utf8($parent_dir);
		print "<a href=\"$href\">[Up]</a> \n";
	}
	if (@dirs) {
		print "<!--<b>Folders:</b>--> <br>";
		foreach $dir (@dirs) {
			$path = $rel_dir ? "$rel_dir/$dir" : $dir;
			print "<a href=\"$script?dir=" . &urlencode_utf8($path) . "\">$dir</a> <br>";
		}
	}
	print "</td></tr></table>\n";

	if (@mp3files) {
		print "<table id=\"mp3list\" __width=98% cellspacing=0 cellpadding=5 border=1 style=\"border-collapse:collapse;\">\n";
		print "<tr><th align=left>ファイル名</th><th align=left>title</th><th align=left>artist</th><th align=left>カバー</th></tr>\n";
		foreach $file (@mp3files) {
			my $file_url = "$cur_url/" . &urlencode_utf8($file);
			my $file_path = "$cur_dir/" . encode('cp932', $file);

			my ($title, $artist) = &get_info_from_mp3($file_path);

			my $cover_html = "<span style=\"color:#666;\">なし</span>";
			if (my $cover = &extract_mp3_cover($file_path)) {
				$cover_html = "<img src=\"data:$cover->{mime};base64,$cover->{data}\" width=96 style=\"border:1px solid #ccc;\">";
			}
			my $play_href = $rel_dir ne '' ? "$script?mode=play&dir=" . &urlencode_utf8($rel_dir) . "&file=" . &urlencode_utf8($file) : "$script?mode=play&file=" . &urlencode_utf8($file);
			print "<tr>\n";
			print "<td><a href=\"$play_href\">$file</a></td>\n";
			print "<td>$title</td>\n";
			print "<td>$artist</td>\n";
			print "<td>$cover_html</td>\n";
			print "</tr>\n";
		}
		print "</table>\n";
	} else {
		print "<p>このフォルダには mp3 ファイルがありません。</p>\n";
	}

	# 全曲連続再生コントロールを追加
	if (@mp3files) {
		print "<div style=\"margin:16px 0;\">";
		print "<button type=button id=\"playAllBtn\" style=\"font-size:16px;padding:8px 14px;margin-right:8px;\">全曲連続再生</button>";
		print "<button type=button id=\"stopAllBtn\" style=\"font-size:16px;padding:8px 14px;display:none;\">停止</button>";
		print "</div>\n";
		print "<div style=\"margin:12px 0; text-align:center;\"><audio id=\"playlist_player\" controls preload=\"none\" playsinline style=\"width:90%; max-width:600px; height:80px; display:none;\"></audio></div>\n";

		# サーバのストリーム URL の配列を出力
		print "<script>\n";
		print "var playlist = [\n";
		foreach $file (@mp3files) {
			my $stream = $rel_dir ne '' ? "$script?mode=stream&dir=" . &urlencode_utf8($rel_dir) . "&file=" . &urlencode_utf8($file) : "$script?mode=stream&file=" . &urlencode_utf8($file);
			print "  '" . $stream . "',\n";
		}
		print "];\n";
		print <<'ENDJS';
var audio = document.getElementById('playlist_player');
var playBtn = document.getElementById('playAllBtn');
var stopBtn = document.getElementById('stopAllBtn');
var index = 0;
function updateButtons(playing){
  if(!playBtn) return;
  if(playing){ playBtn.textContent = '連続再生中...'; stopBtn.style.display = 'inline-block'; }
  else { playBtn.textContent = '全曲連続再生'; stopBtn.style.display = 'none'; }
}
function playIndex(i){
  if(!audio) return;
  if(!playlist || playlist.length === 0) return;
  audio.src = playlist[i];
  audio.style.display = 'inline-block';
  audio.play().catch(function(e){});
  updateButtons(true);
}
playBtn.addEventListener('click', function(){ index = 0; playIndex(index); });
stopBtn.addEventListener('click', function(){ if(audio){ audio.pause(); audio.currentTime = 0; audio.src = ''; updateButtons(false); } });
audio.addEventListener('ended', function(){ index++; if(index < playlist.length){ playIndex(index); } else { updateButtons(false); audio.style.display = 'none'; } });
ENDJS
		print "</script>\n";
	}

	print "<br><a href=\"http://cgi-design.net\" target=\"_blank\">CGI-design</a>\n";
}

sub extract_mp3_cover {
	my $path = shift;
	open(my $fh, '<:raw', $path) || return undef;
	my $hdr;
	read($fh, $hdr, 10) == 10 || return undef;
	return undef unless substr($hdr, 0, 3) eq 'ID3';
	my $version = ord(substr($hdr, 3, 1));
	my $flags = ord(substr($hdr, 5, 1));
	my $tag_size = &syncsafe_to_int(substr($hdr, 6, 4));
	read($fh, my $tag_data, $tag_size) == $tag_size || return undef;
	my $pos = 0;
	while ($pos + 10 <= length($tag_data)) {
		my $frame_id;
		my $frame_size;
		my $frame_header_len;
		if ($version == 2) {
			$frame_id = substr($tag_data, $pos, 3);
			$frame_size = unpack('N', "\0" . substr($tag_data, $pos + 3, 3));
			$frame_header_len = 6;
		} else {
			$frame_id = substr($tag_data, $pos, 4);
			$frame_size = $version == 4 ? &syncsafe_to_int(substr($tag_data, $pos + 4, 4)) : unpack('N', substr($tag_data, $pos + 4, 4));
			$frame_header_len = 10;
		}
		last if $frame_size <= 0 || $pos + $frame_header_len + $frame_size > length($tag_data);
		my $frame_data = substr($tag_data, $pos + $frame_header_len, $frame_size);
		if ($frame_id eq 'APIC' || $frame_id eq 'PIC') {
			my ($mime, $image_data) = &parse_apic($frame_id, $frame_data);
			close $fh;
			return undef unless $mime && $image_data;
			return { mime => $mime, data => encode_base64($image_data, '') };
		}
		$pos += $frame_header_len + $frame_size;
	}
	close $fh;
	return undef;
}

sub parse_apic {
	my ($frame_id, $data) = @_;
	my $charset = ord(substr($data, 0, 1));
	my $offset = 1;
	my $mime;
	if ($frame_id eq 'PIC') {
		my $format = substr($data, $offset, 3);
		$mime = $format =~ /PNG/i ? 'image/png' : 'image/jpeg';
		$offset += 3;
	} else {
		my $end = index($data, "\0", $offset);
		return undef if $end < 0;
		$mime = substr($data, $offset, $end - $offset);
		$offset = $end + 1;
	}
	$offset += 1; # picture type
	my $term = ($charset == 1 || $charset == 2 || $charset == 3) ? "\0\0" : "\0";
	my $desc_end = index($data, $term, $offset);
	if ($desc_end < 0) {
		$desc_end = index($data, "\0", $offset);
	}
	$desc_end = length($data) if $desc_end < 0;
	$offset = $desc_end + length($term);
	my $image_data = substr($data, $offset);
	return ($mime, $image_data);
}

sub syncsafe_to_int {
	my $bytes = shift;
	my @b = unpack('C4', $bytes);
	return ($b[0] << 21) | ($b[1] << 14) | ($b[2] << 7) | $b[3];
}

###
# Get album image for a folder: first try Folder.jpg, then extract from first MP3
sub get_album_image {
	my $folder_path = shift;
	my $display_name = shift;
	
	# Check if Folder.jpg exists
	my $folder_jpg = "$folder_path/Folder.jpg";
	if (-f $folder_jpg) {
		# Read and encode as base64
		if (open(my $fh, '<:raw', $folder_jpg)) {
			my $data;
			while (read($fh, my $buf, 4096)) {
				$data .= $buf;
			}
			close($fh);
			return { mime => 'image/jpeg', data => encode_base64($data, ''), source => 'folder' };
		}
	}
	
	# Try to get cover from first mp3 file
	if (opendir(my $dh, $folder_path)) {
		my @mp3files = ();
		while (my $file = readdir($dh)) {
			if ($file =~ /\.mp3$/i && -f "$folder_path/$file") {
				push(@mp3files, $file);
			}
		}
		closedir($dh);
		
		if (@mp3files) {
			@mp3files = sort(@mp3files);
			my $first_mp3 = $mp3files[0];
			my $mp3_path = "$folder_path/$first_mp3";
			if (my $cover = &extract_mp3_cover($mp3_path)) {
				$cover->{source} = 'mp3';
				return $cover;
			}
		}
	}
	
	return undef;
}

# Recursively scan all folders and collect album information
sub get_all_albums {
	my $base_dir = shift;
	my $rel_prefix = shift || '';
	my @albums = ();
	
	if (!opendir(my $dh, $base_dir)) {
		return @albums;
	}
	
	my @subdirs = ();
	while (my $file = readdir($dh)) {
		next if $file eq '.' || $file eq '..';
		my $full_path = "$base_dir/$file";
		if (-d $full_path) {
			push(@subdirs, $file);
		}
	}
	closedir($dh);
	
	@subdirs = sort(@subdirs);
	
	foreach my $dir (@subdirs) {
		my $full_path = "$base_dir/$dir";
		my $display_name = &decode_cp932($dir);
		my $rel_path = $rel_prefix ? "$rel_prefix/$display_name" : $display_name;
		
		# Check if this folder has mp3 files
		my $has_mp3 = 0;
		if (opendir(my $dh2, $full_path)) {
			while (my $file = readdir($dh2)) {
				if ($file =~ /\.mp3$/i && -f "$full_path/$file") {
					$has_mp3 = 1;
					last;
				}
			}
			closedir($dh2);
		}
		
		if ($has_mp3) {
			# This folder has mp3 files; try to get album image
			my $image = &get_album_image($full_path, $display_name);
			if ($image) {
				push(@albums, {
					name => $display_name,
					rel_path => $rel_path,
					image => $image
				});
			}
		} else {
			# Recursively search subdirectories
			my @sub_albums = &get_all_albums($full_path, $rel_path);
			push(@albums, @sub_albums);
		}
	}
	
	return @albums;
}

###
# Album listing page
sub album {
	&header;
	print "</head>\n";
	print "<body background=\"$bg_img\" bgcolor=\"$bg_color\"><center>\n";
	print "<table width=98%><tr><td width=60 valign=top>";
	if ($home) {print "<a href=\"$home\">HOME</a>";}
	print "</td><td align=center><font color=\"$title_color\" size=\"+1\"><b>$title - アルバム一覧</b></font></td><td width=60></td></tr></table>\n";
	
	# Get all albums
	my $savedir_raw = encode('cp932', $savedir);
	my @albums = &get_all_albums($savedir_raw);
	
	if (@albums == 0) {
		print "<p>アルバムが見つかりませんでした。</p>\n";
	} else {
		# Display albums in a CSS grid
		print "<style>\n";
		print ".album-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 20px; margin: 20px auto; width: 90%; max-width: 1200px; }\n";
		print ".album-item { text-align: center; cursor: pointer; }\n";
		print ".album-image { width: 100%; aspect-ratio: 1; border: 1px solid #ccc; border-radius: 8px; object-fit: cover; }\n";
		print ".album-image:hover { border-color: #666; box-shadow: 0 2px 8px rgba(0,0,0,0.2); }\n";
		print ".album-name { margin-top: 8px; word-break: break-all; font-size: 14px; }\n";
		print "</style>\n";
		
		print "<div class=\"album-grid\">\n";
		foreach my $album (@albums) {
			my $folder_link = "$script?dir=" . &urlencode_utf8($album->{rel_path});
			my $img_src = "data:$album->{image}->{mime};base64,$album->{image}->{data}";
			print "<div class=\"album-item\">\n";
			print "  <a href=\"$folder_link\" style=\"text-decoration: none;\">\n";
			print "    <img src=\"$img_src\" class=\"album-image\" alt=\"$album->{name}\">\n";
			print "    <div class=\"album-name\">$album->{name}</div>\n";
			print "  </a>\n";
			print "</div>\n";
		}
		print "</div>\n";
	}
	
	print "<br><a href=\"http://cgi-design.net\" target=\"_blank\">CGI-design</a>\n";
}

###
sub play {
	&header;
	print "</head>\n";

	my $file = $in{'file'} || '';
	if ($file eq '') { &error("再生するファイルが指定されていません"); }

	$rel_dir = $in{'dir'} || '';
	$rel_dir =~ s/\\/\//g;
	@parts = grep {$_ ne '' && $_ ne '.'} split('/', $rel_dir);
	@safe_parts = ();
	foreach $part (@parts) {
		if ($part eq '..') { pop(@safe_parts) if @safe_parts; } else { push(@safe_parts,$part); }
	}
	$rel_dir = join('/', @safe_parts);
	$rel_dir_raw = $rel_dir ? encode('cp932', $rel_dir) : '';
	$cur_dir = $rel_dir_raw ? "$savedir/$rel_dir_raw" : $savedir;
	$cur_url = $rel_dir ? "$loaddir/$rel_dir" : $loaddir;

	my $file_path = "$cur_dir/" . encode('cp932', $file);
	my $file_url = "$cur_url/" . &urlencode_utf8($file);
	my $back_href = $rel_dir ne '' ? "$script?dir=" . &urlencode_utf8($rel_dir) : $script;

	# Build list of mp3 files in current directory for AJAX-based navigation
	my @mp3files_play = ();
	if (-d $cur_dir) {
		opendir(my $dh, $cur_dir) || &error("OPEN ERROR");
		while (my $f = readdir($dh)) {
			next if $f eq '.' || $f eq '..';
			if (-f "$cur_dir/$f" && $f =~ /\.mp3$/i) {
				my $display = &decode_cp932($f);
				push(@mp3files_play, $display);
			}
		}
		closedir($dh);
		@mp3files_play = sort(@mp3files_play);
	}

	# Find current track index
	my $current_idx = 0;
	for (my $i = 0; $i <= $#mp3files_play; $i++) {
		if ($mp3files_play[$i] eq $file) { $current_idx = $i; last; }
	}

	print "<body background=\"$bg_img\" bgcolor=\"$bg_color\"><center>\n";
	print "<table width=98%><tr><td width=60 valign=top>";
	if ($home) {print "<a href=\"$home\">HOME</a>";}
	print "</td><td align=center><font color=\"$title_color\" size=\"+1\"><b>$title</b></font></td><td width=60></td></tr></table>\n";

	print "<p><a href=\"$back_href\">&laquo; 一覧に戻る</a></p>\n";
	print "<h3 id=\"trackTitle\">$file</h3>\n";

	if (my $cover = &extract_mp3_cover($file_path)) {
		print "<div id=\"coverDiv\"><img id=\"coverImg\" src=\"data:$cover->{mime};base64,$cover->{data}\" style=\"max-width:400px;border:1px solid #ccc;\"></div>\n";
	} else {
		print "<div id=\"coverDiv\" style=\"color:#666;\">カバー画像なし</div>\n";
	}

	my ($title, $artist) = &get_info_from_mp3($file_path);
	print "<p id=\"trackInfo\">$title<br>$artist</p>\n";

	my $stream_url = $rel_dir ne '' ? "$script?mode=stream&dir=" . &urlencode_utf8($rel_dir) . "&file=" . &urlencode_utf8($file) : "$script?mode=stream&file=" . &urlencode_utf8($file);
	print "<div style=\"margin:30px auto; text-align:center;\"><audio id=\"audio_player\" controls preload=\"auto\" playsinline style=\"width:90%; max-width:600px; height:80px; display:inline-block; vertical-align:middle;\"><source src=\"$stream_url\" type=\"audio/mpeg\">ブラウザが audio タグに対応していません。</audio></div>\n";
	print "<div style=\"height:40px;\"></div>\n";

	# Prev / Next buttons (always enabled for AJAX navigation)
	print "<div style=\"margin:12px 0;\">";
	print "<button type=button id=\"prevButton\" style=\"font-size:16px;padding:10px 16px;margin-right:8px;\">&#9664; 前の曲</button>\n";
	# Use empty spans for icon and label; icons will be set by JS using String.fromCodePoint
	print "<button type=button id=\"playButton\" style=\"font-size:18px; padding:14px 22px; border-radius:10px; border:1px solid #666; background:#f5f5f5; color:#000; cursor:pointer;\"><span id=\"playIcon\"></span> <span id=\"playLabel\">再生</span></button>\n";
	print "<button type=button id=\"nextButton\" style=\"font-size:16px;padding:10px 16px;margin-left:8px;\">次の曲 &#9654;</button>\n";
	print "</div>\n";

	# Lyrics section (moved below buttons)
	print "<div id=\"lyricsSection\" style=\"margin:12px auto; width:90%; max-width:800px; text-align:left;\">\n";
	print "  <h4 id=\"lyricsHeading\">歌詞</h4>\n";
	print "  <div id=\"lyricsText\" style=\"white-space:pre-wrap; border:1px dashed #ccc; padding:8px; background:#fff; max-width:100%; text-align:left; min-height:120px;\"></div>\n";
	print "</div>\n";
	
	# Output playlist data as JSON, then initialize player once DOM is ready
	my @playlist_objects = ();
	for (my $i = 0; $i <= $#mp3files_play; $i++) {
		my $fname = $mp3files_play[$i];
		my $file_path_for_info = "$cur_dir/" . encode('cp932', $fname);
		my ($t, $a) = &get_info_from_mp3($file_path_for_info);
		my $stream = $rel_dir ne '' ? "$script?mode=stream&dir=" . &urlencode_utf8($rel_dir) . "&file=" . &urlencode_utf8($fname) : "$script?mode=stream&file=" . &urlencode_utf8($fname);
		my $lyrics = "";
		my $txt_path = "$cur_dir/" . encode('cp932', $fname . '.txt');
		if (-f $txt_path) {
			$lyrics = &read_text_file($txt_path);
		} else {
			$lyrics = &get_lyrics_from_mp3($file_path_for_info);
		}
		push @playlist_objects, {
			file => $fname,
			title => $t,
			artist => $a,
			stream => $stream,
			lyrics => $lyrics,
		};
	}
	my $playlist_json = JSON::PP->new->ascii->encode(\@playlist_objects);
	$playlist_json =~ s#</script>#<\/script>#gi;
	$playlist_json =~ s#<!--#<\!--#gi;
	print "<script>\n";
	print "var playlistData = $playlist_json;\n";
	print "var currentIndex = $current_idx;\n";
	print "var audio, btn, prevBtn, nextBtn;\n";

	print <<'END_SCRIPT';
function setTrack(idx) {
  if (idx < 0 || idx >= playlistData.length) return;
  var track = playlistData[idx];
  document.getElementById('trackTitle').textContent = track.file;
  document.getElementById('trackInfo').innerHTML = track.title + '<br>' + track.artist;
  document.getElementById('lyricsText').innerHTML = track.lyrics || '<span style="color:#666;">歌詞はありません</span>';
  audio.src = track.stream;
  audio.load();
  currentIndex = idx;
  updatePrevNextButtons();
}

function updatePrevNextButtons() {
  if (prevBtn) prevBtn.disabled = (currentIndex <= 0);
  if (nextBtn) nextBtn.disabled = (currentIndex >= playlistData.length - 1);
}

function initializePlayer() {
  audio = document.getElementById('audio_player');
  btn = document.getElementById('playButton');
  prevBtn = document.getElementById('prevButton');
  nextBtn = document.getElementById('nextButton');
	// define play/pause icons via codepoints to avoid embedding them in Shift_JIS output
	var playIconChar = String.fromCodePoint(0x25B6); // ▶
	var pauseIconChar = String.fromCodePoint(0x23F8); // ⏸
	function updatePlayButton(playing) {
		if (!btn) return;
		var iconEl = document.getElementById('playIcon');
		var labelEl = document.getElementById('playLabel');
		if (!iconEl || !labelEl) {
			btn.innerHTML = '<span id="playIcon"></span> <span id="playLabel"></span>';
			iconEl = document.getElementById('playIcon');
			labelEl = document.getElementById('playLabel');
		}
		iconEl.textContent = playing ? pauseIconChar : playIconChar;
		labelEl.textContent = playing ? '一時停止' : '再生';
	}
	if (btn && audio) {
		btn.addEventListener('click', function() { if (audio.paused) { audio.play(); } else { audio.pause(); } });
		audio.addEventListener('play', function() { updatePlayButton(true); });
		audio.addEventListener('pause', function() { updatePlayButton(false); });
		updatePlayButton(!audio.paused);
	}
  if (prevBtn) { prevBtn.addEventListener('click', function() { if (currentIndex > 0) { setTrack(currentIndex - 1); audio.play(); } }); }
  if (nextBtn) { nextBtn.addEventListener('click', function() { if (currentIndex < playlistData.length - 1) { setTrack(currentIndex + 1); audio.play(); } }); }
  if (audio) { audio.addEventListener('ended', function() { if (currentIndex < playlistData.length - 1) { setTrack(currentIndex + 1); audio.play(); } }); }
  setTrack(currentIndex);
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initializePlayer);
} else {
  initializePlayer();
}

window.onerror = function(message, source, lineno, colno, error) {
  if (window.console && window.console.error) {
    window.console.error('viewmp3 JS error:', message, 'at', source + ':' + lineno + ':' + colno, error);
  }
};
</script>
END_SCRIPT
	print "<br><a href=\"http://cgi-design.net\" target=\"_blank\">CGI-design</a>\n";
}

### stream raw mp3 data (supports simple Range requests)
sub stream {
	my $file = $in{'file'} || '';
	if ($file eq '') { &error("ストリームするファイルが指定されていません"); }
	$rel_dir = $in{'dir'} || '';
	$rel_dir =~ s/\\/\//g;
	@parts = grep {$_ ne '' && $_ ne '.'} split('/', $rel_dir);
	@safe_parts = ();
	foreach $part (@parts) { if ($part eq '..') { pop(@safe_parts) if @safe_parts; } else { push(@safe_parts,$part); } }
	$rel_dir = join('/', @safe_parts);
	$rel_dir_raw = $rel_dir ? encode('cp932', $rel_dir) : '';
	$cur_dir = $rel_dir_raw ? "$savedir/$rel_dir_raw" : $savedir;
	my $file_path = "$cur_dir/" . encode('cp932', $file);

	open(my $fh, '<:raw', $file_path) || &error("ファイルを開けません");
	binmode STDOUT;
	my $size = -s $file_path;

	my $range = $ENV{'HTTP_RANGE'} || '';
	if ($range =~ /bytes=(\d+)-(\d*)/) {
		my $start = $1;
		my $end = $2 ne '' ? $2 : $size - 1;
		$end = $size - 1 if $end > $size - 1;
		my $len = $end - $start + 1;
		seek($fh, $start, 0);
		print "Status: 206 Partial Content\n";
		print "Content-Type: audio/mpeg\n";
		print "Accept-Ranges: bytes\n";
		print "Content-Range: bytes $start-$end/$size\n";
		print "Content-Length: $len\n\n";
		my $buf;
		my $read = 0;
		while ($read < $len) {
			my $toread = ($len - $read) > 8192 ? 8192 : ($len - $read);
			my $n = read($fh, $buf, $toread);
			last unless $n;
			print $buf;
			$read += $n;
		}
	} else {
		print "Content-Type: audio/mpeg\n";
		print "Content-Length: $size\n\n";
		my $buf;
		while (read($fh, $buf, 8192)) { print $buf; }
	}
	close $fh;
	exit;
}

sub read_text_file {
	my $path = shift;
	open(my $fh, '<:raw', $path) || return '';
	local $/;
	my $raw = <$fh>;
	close $fh;
	my $s = eval { decode('cp932', $raw, Encode::FB_CROAK) };
	if ($@ || !defined($s)) { $@ = ''; $s = eval { decode('utf8', $raw, Encode::FB_CROAK) }; }
	$s = defined($s) ? $s : $raw;
	$s =~ s/&/&amp;/g; $s =~ s/</&lt;/g; $s =~ s/>/&gt;/g;
	$s =~ s/\r\n|\r|\n/<br>/g;
	return $s;
}

sub get_lyrics_from_mp3 {
	my $path = shift;
	my $mp3 = MP3::Tag->new($path);
	$mp3->get_tags();
	if (exists $mp3->{ID3v2}) {
		my ($info, $long) = $mp3->{ID3v2}->get_frame("USLT");
		my $lyrics = defined($info->{Text}) ? $info->{Text} : '';

		my $enc = Encode::Guess::guess_encoding($lyrics, qw/cp932 euc-jp 7bit-jis utf8/);
		$lyrics = decode($enc->name, $lyrics) if ref($enc) && $enc->name ne 'utf8';

		$lyrics =~ s/&/&amp;/g; $lyrics =~ s/</&lt;/g; $lyrics =~ s/>/&gt;/g;
		$lyrics =~ s/\r\n|\r|\n/<br>/g;

		return $lyrics;
	}
	return '';
}

use Encode::Guess;

sub get_info_from_mp3 {
	my $path = shift;
	my $mp3 = MP3::Tag->new($path);
	my $title = '';
	my $artist = '';
	$mp3->get_tags();
	if (exists $mp3->{ID3v2}) {
		$artist = $mp3->{ID3v2}->get_frame("TPE1");
		$title = $mp3->{ID3v2}->get_frame("TIT2");

		my $enc = Encode::Guess::guess_encoding($title, qw/cp932 euc-jp 7bit-jis utf8/);
		$title = Encode::decode($enc->name, $title) if ref($enc) && $enc->name ne 'utf8';

		$enc = Encode::Guess::guess_encoding($artist, qw/cp932 euc-jp 7bit-jis utf8/);
		$artist = Encode::decode($enc->name, $artist) if ref($enc) && $enc->name ne 'utf8';
	}

	return ($title, $artist);
}

###
sub admin {
	&header;
	print "</head>\n";
	print "<body><center>\n";
	print "<table width=97%><tr><td><a href=\"$script\">Return</a></td></tr></table>\n";
	$inpass = $in{'pass'};
	if ($inpass eq '') {
		print "<br><br><br><br><h4>パスワードを入力してください</h4>\n";
		print "<form action=\"$script\" method=POST>\n";
		print "<input type=hidden name=mode value=\"admin\">\n";
		print "<input type=password size=10 maxlength=8 name=pass>\n";
		print "<input type=submit value=\"送信\">\n";
		print "</form>\n";
		print "</center></body></html>\n";
		exit;
	}
	$mat = &decrypt($inpass,$pass);
	if (!$mat) {&error("パスワード認証に失敗しました");}

	if ($in{'wrt'}) {
		if ($in{'newpass'} ne '') {$pass = &crypt($in{'newpass'});}
		$title = $in{'title'};
		$home = $in{'home'};		$bg_img = $in{'bg_img'};
		$savedir = $in{'savedir'};	$loaddir = $in{'loaddir'};
		$colors = $in{'colors'};	$colors =~ s/\0/,/g;
		$img_h = $in{'img_h'};

		open (OUT,">$opfile") || &error("OPEN ERROR");
		print OUT "$pass<>$title<>$home<>$bg_img<>$savedir<>$loaddir<>$colors<>$img_h";
		close OUT;
	}
	print "設定内容を変更・保存できます。<br><br>\n";
	print "<form action=\"$script\" method=POST>\n";
	print "<input type=hidden name=mode value=\"admin\">\n";
	print "<input type=hidden name=pass value=\"$inpass\">\n";
	print "<input type=submit name=wrt value=\"保存する\"><br><br>\n";

	print "<table bgcolor=\"#dddddd\" cellspacing=10><tr><td><table cellspacing=1 cellpadding=0>\n";
	print "<tr><td><b>サイトタイトル</b></td><td><input type=text size=60 name=title value=\"$title\"></td></tr>\n";
	print "<tr><td><b>HOMEのURL</b></td><td><input type=text size=60 name=home value=\"$home\"></td></tr>\n";
	print "<tr><td><b>背景</b></td><td><input type=text size=60 name=bg_img value=\"$bg_img\"></td></tr>\n";
	print "<tr><td><b>写真保存ディレクトリ</b></td><td><input type=text size=60 name=savedir value=\"$savedir\"></td></tr>\n";
	print "<tr><td><b>写真表示用ディレクトリ</b></td><td><input type=text size=60 name=loaddir value=\"$loaddir\"></td></tr>\n";

	print "<tr><td></td><td><a href=\"$base/color.htm\" target=\"_blank\">カラーパレット</a></td></tr>\n";
	@name = ('背景色','タイトル色');
	@colors = split(/,/,$colors);
	for (0 .. $#name) {
		print "<tr><td><b>$name[$_]</b></td><td><table cellspacing=0 cellpadding=0><tr>\n";
		print "<td><input type=text size=10 name=colors value=\"$colors[$_]\" style=\"ime-mode:inactive;\"></td>\n";
		print "<td width=5></td><td width=80 bgcolor=\"$colors[$_]\"></td></tr></table></td></tr>\n";
	}
	print "<tr><td><b>サムネイル画像</b></td><td>縦<input type=text size=4 name=img_h value=\"$img_h\" style=\"text-align:right; ime-mode:disabled;\">px</td></tr>\n";
	print "<tr><td><b>パスワード入力</b></td><td><input type=password size=10 maxlength=8 name=newpass> ※パスワードは8文字以内です</td></tr>\n";
	print "</table></td></tr></table></form>\n";
}

###
sub crypt {
	@salt = ('a' .. 'z','A' .. 'Z','0' .. '9');
	srand;
	$salt = "$salt[int(rand($#salt))]$salt[int(rand($#salt))]";
	return crypt($_[0],$salt);
}

###
sub decrypt {
	$salt = $_[1] =~ /^\$1\$(.*)\$/ && $1 || substr($_[1],0,2);
	if (crypt($_[0],$salt) eq $_[1] || crypt($_[0],'$1$' . $salt) eq $_[1]) {return 1;}
	return 0;
}

###
sub urlencode {
	my $s = shift;
	my $bytes = encode('cp932', $s);
	$bytes =~ s/([^A-Za-z0-9\-\._])/sprintf("%%%02X", ord($1))/seg;
	return $bytes;
}

sub urlencode_utf8 {
	my $s = shift;
	my $bytes = encode('utf8', $s);
	$bytes =~ s/([^A-Za-z0-9\-\._])/sprintf("%%%02X", ord($1))/seg;
	return $bytes;
}

###
sub error {
	if (!$head) {&header; print "</head><body><center>\n";}
	print "<br><br><br><br><h3>ERROR !!</h3><font color=red><b>$_[0]</b></font>\n";
	print "</center></body></html>\n";
	exit;
}
