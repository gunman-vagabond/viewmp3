use strict;
use warnings;
use Encode;
use Data::Dumper;
my $q = 'mode=play&dir=%83A%83%8B%83o%83%80%2FAKB48%2FAKB48%20-%20%90_%8B%C8%82%BD%82%BF&file=03%20%E5%A4%A7%E5%A3%B0%E3%83%80%E3%82%A4%E3%83%A4%E3%83%A2%E3%83%B3%E3%83%89.mp3';
my %in;
for (split(/&/, $q)) {
  my ($n,$val) = split(/=/, $_, 2);
  $val =~ tr/+/ /;
  $val =~ s/%([A-Fa-f0-9]{2})/chr(hex($1))/eg;
  my $decoded = eval { decode('cp932', $val, Encode::FB_CROAK) };
  if (!defined($decoded) || $@) {
    $@ = '';
    $decoded = eval { decode('utf8', $val, Encode::FB_CROAK) };
    $@ = '';
  }
  $val = defined($decoded) ? $decoded : $val;
  $in{$n} = $val;
}
print Dumper(\%in);
