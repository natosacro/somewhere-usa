#!/bin/bash
# usage: plfetch.sh Folder_Name st
set -e
F=$1; s=$2; cd "$(dirname "$0")/pl"
[ -s "$s.tsv" ] && exit 0
d=$(mktemp -d "$PWD/tmp.$s.XXXX")
for i in 1 2 3; do curl -sSf -o "$d/z.zip" "https://www2.census.gov/programs-surveys/decennial/2020/data/01-Redistricting_File--PL_94-171/$F/${s}2020.pl.zip" && break; sleep 3; done
unzip -q -o "$d/z.zip" "${s}geo2020.pl" "${s}000012020.pl" -d "$d"
awk -F'|' 'NR==FNR{ if($3=="160" && $5=="00") g[$8]=$10; next } ($5 in g){print g[$5]"\t"$6}' "$d/${s}geo2020.pl" "$d/${s}000012020.pl" > "$s.tsv.tmp"
mv "$s.tsv.tmp" "$s.tsv"; rm -rf "$d"; echo "$s $(wc -l < $s.tsv)"
