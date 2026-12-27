#!/bin/sh
# Fetches what the scripts start from: the body that every figure is modelled over, and the recorded instruments.
# About 3.5 GB. Only the art needs makehuman (150 MB), and only the music needs the rest.
#   sh workshop/fetch.sh              everything
#   sh workshop/fetch.sh makehuman    or one of: makehuman, vsco, vcsl, sso
set -e
cd "$(dirname "$0")"
DOWNLOADS=${DOWNLOADS:-$PWD/downloads}
mkdir -p "$DOWNLOADS"

# name, address, version, then the folders that are needed
get() {
  name=$1 address=$2 version=$3
  shift 3
  if [ -d "$DOWNLOADS/$name" ]; then echo "$name is here already" && return; fi
  echo "fetching $name"
  git clone --quiet --filter=blob:none --no-checkout "https://github.com/$address" "$DOWNLOADS/$name"
  git -C "$DOWNLOADS/$name" sparse-checkout set --no-cone "$@"
  git -C "$DOWNLOADS/$name" checkout --quiet "$version"
}

for part in ${*:-makehuman vsco vcsl sso}; do
  case $part in
    makehuman) # the base figure and its shapes: CC0
      get makehuman makehumancommunity/makehuman a8bc2d54ff0ac92e78ff71431b1023eda42bf482 \
        '/LICENSE*' /makehuman/data/3dobjs/base.obj /makehuman/data/rigs/default_weights.mhw /makehuman/data/targets/ \
        '!/makehuman/data/targets/*/images/'
      ;;
    vsco) # Versilian Studios Chamber Orchestra 2, Community Edition: CC0
      get vsco sgossner/VSCO-2-CE 52ceb8232052f43e60090dbdccc6eff7d0252ac2 \
        '/LICENSE' '/Brass/F Horn/stac/' '/Brass/F Horn/sus/' '/Brass/Tenor Trombone/stac/' '/Brass/Tenor Trombone/sus/' \
        '/Brass/Trumpet/sus/' '/Brass/Tuba/stac/' '/Brass/Tuba/sus/' '/Percussion/Timpani/' '/Strings/Cello Section/' \
        '/Strings/Solo Contrabass/' '/Strings/Solo Violin/' '/Strings/Viola Section/' '/Strings/Violin Section/' \
        '/Woodwinds/Bassoon/' '/Woodwinds/Clarinet/' '/Woodwinds/Flute/expvib/' \
        '/VSCO 1 Percussion/drums/other/ethnic/giant/'
      ;;
    vcsl) # Versilian Community Sample Library: CC0
      struck='/Idiophones/Struck Idiophones' drums='/Membranophones/Struck Membranophones'
      get vcsl sgossner/VCSL 7f9e4b50cf48d03092cbcb8091c77bc67cd81409 \
        '/LICENSE' '/Aerophones/Edge-blown Aerophones/Pipe Organ/' '/Chordophones/Composite Chordophones/Concert Harp/' \
        '/Chordophones/Zithers/Harpsichord, Flemish/Sustains/' '/Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/' \
        "$struck/Anvil/" "$struck/Clash Cymbals 1/" "$struck/Glockenspiel/" "$struck/Gong 1/" "$struck/Ratchet/" \
        "$struck/Slapstick/" "$struck/Suspended Cymbal 1/" "$struck/Triangles/" "$struck/Tubular Bells 1/" \
        "$struck/Tubular Bells 2/" "$struck/Woodblock/" "$struck/Xylophone/Hard Mallets/" "$drums/Bass Drum 1/" \
        "$drums/Bass Drum 2/" "$drums/Snare Drum, Rope Tension/Low/"
      ;;
    sso) # Sonatina Symphonic Orchestra by Mattias Westlund: CC Sampling Plus 1.0
      samples='/Sonatina Symphonic Orchestra/Samples'
      get sso peastman/sso 825e240ee518103e11903c49f42983914ed713cc \
        /LICENSE /README.md "$samples/Celeste/" "$samples/Cello/" "$samples/Chorus/" "$samples/Crotales/"
      ;;
    *) echo "Which one: makehuman, vsco, vcsl or sso?" && exit 1 ;;
  esac
done
