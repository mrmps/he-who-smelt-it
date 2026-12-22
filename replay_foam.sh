#!/usr/bin/env bash
set -eu
export WM_PROJECT_DIR=${WM_PROJECT_DIR:-/usr/share/openfoam}
restart(){
  export src="runs/foam/$1" dst="runs/frames/$1"
  mkdir -p "$dst"
  cp -R "$src"/{constant,system,20} "$dst/"
  cd "$dst"
  sed -i 's/startTime 0;/startTime 20;/;s/writeInterval 125;/writeInterval 10;/' system/controlDict
  touch elevator.foam
  buoyantBoussinesqPimpleFoam > solve.log 2>&1
  tail -4 solve.log
}
export -f restart
printf '%s\n' E B A C D F WALE-E | xargs -P "${JOBS:-6}" -n 1 bash -ec 'restart "$1"' _
