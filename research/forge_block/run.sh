# run.sh <set> <job> <seconds> <seed> <profile> <outdir> : head-to-head against Default
ulimit -c 0; cd "$(dirname "$0")/../../../forge/forge-gui"; mkdir -p "$6"
exec java -Xmx3g -XX:+UseSerialGC -jar ../forge-gui-desktop/target/forge-gui-desktop-2.0.17-SNAPSHOT-jar-with-dependencies.jar sim \
  -D ../../data/research/forge_debias/decks/$1/job$2 -h2h $3 -s $4 -a $5 Default -mc off -q > "$6/$5.Default.$1.$2.$4.out" 2>&1
