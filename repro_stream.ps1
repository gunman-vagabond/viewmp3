$env:REQUEST_METHOD = 'GET'
$env:QUERY_STRING = 'mode=stream&dir=%83A%83%8B%83o%83%80%2FAKB48%2FAKB48%20-%20%90_%8B%C8%82%BD%82%BF&file=03%20%E5%A4%A7%E5%A3%B0%E3%83%80%E3%82%A4%E3%83%A4%E3%83%A2%E3%83%B3%E3%83%89.mp3'
perl viewmp3.cgi > out_stream.txt
Get-Content out_stream.txt -TotalCount 10
