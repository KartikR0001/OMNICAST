#!/bin/bash
P="pipeline quality app ai orchestration cli.py scripts experiments datasets/acquisition datasets/validation"
I='--include=*.py --include=*.html --include=*.yaml'
echo "## grep 1: mock|fake|dummy|stub|placeholder|TODO|FIXME|hardcod|lorem|sample_output|example_output"
grep -rnIiE "mock|fake|dummy|stub|placeholder|TODO|FIXME|hardcod|lorem|sample_output|example_output" $P $I
echo; echo "## grep 2: result-like numeric literals"
grep -rnIE "0\.9[0-9]|\bwer *=|\bcer *=|\brtf *=|11\.32|53\.578|4\.734|5\.92|9\.90|4\.45|56\.29|65\.94|0\.571|134\.3|4\.80|31\.63|47\.35|7549|86%" $P $I
echo; echo "## grep 3: random"
grep -rnIE "random\.|np\.random" $P --include=*.py
echo; echo "## grep 4: sleep"
grep -rnIE "time\.sleep|asyncio\.sleep|setTimeout|setInterval" $P $I
echo; echo "## grep 5: broad except"
grep -rnIE -A2 "except( Exception)?( as [a-z_]+)?:" pipeline quality app ai orchestration cli.py --include=*.py
echo; echo "## grep 6: env switches"
grep -rnIE "os\.environ|getenv|DEMO" $P --include=*.py
echo; echo "## grep 7: fixtures/review/cached json read at runtime in production paths"
grep -rnIE "tests/fixtures|review/|json\.load|read_text\(\)" pipeline quality app ai orchestration cli.py --include=*.py
