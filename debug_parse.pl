use strict;
use warnings;
use Encode;
my $q = 'mode=play&dir=%83A%83%8B%83o%83%80%2FAKB48%2FAKB48%20-%20%90_%8B%C8%82%BD%82%BF&file=03%20%E5%A4%A7%E5%A3%B0%E3%83%80%E3%82%A4%E3%83%A4%E3%83%A2%E3%83%B3%E3%83%89.mp3';
for (split(/&/, $q)) {
  my ($n,$val) = split(/=/, $_, 2);
  $val =~ tr/+/ /;
  $val =~ s/%([A-Fa-f0-9]{2})/chr(hex($1))/eg;
  printf "PARAM=%s RAW=%s\n", $n, join(' ', map { sprintf('%02X', ord($_)) } split(//,$val));
  my $decoded;
  $decoded = eval { decode('cp932', $val, Encode::FB_CROAK) };
  if ($@) { print "cp932 failed: $@\n"; }
  else { print "cp932 ok: ".(defined($decoded)?$decoded:'undef')."\n"; }
  $decoded = eval { decode('utf8', $val, Encode::FB_CROAK) };
  if ($@) { print "utf8 failed: $@\n"; } else { print "utf8 ok: ".(defined($decoded)?$decoded:'undef')."\n"; }
  print "---\n";
}
