#!/usr/bin/env bash
set -eu
export WM_PROJECT_DIR=${WM_PROJECT_DIR:-/usr/share/openfoam}
run_case(){
  cd "runs/foam/$1"
  checkMesh >mesh.log 2>&1
  grep -q 'Mesh OK' mesh.log
  buoyantBoussinesqPimpleFoam > solve.log 2>&1
  tail -4 solve.log
}
export -f run_case
printf '%s\n' E WALE-E B A C D F | xargs -P "${JOBS:-6}" -n 1 bash -ec 'run_case "$1"' _
