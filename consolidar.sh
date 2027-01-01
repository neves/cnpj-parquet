#!/usr/bin/env bash
set -euo pipefail
mkdir -p final
for name in Cnaes Motivos Municipios Naturezas Paises Qualificacoes Simples; do
  cp "$name.parquet" "final/${name,,}.parquet"
done
for name in Empresas Socios Estabelecimentos; do
  time ./consolidar "$name" > "$name.log" &
  pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
cat Empresas.log Socios.log Estabelecimentos.log
test -f final/estabelecimentos.parquet
test -f final/estabelecimentos-texto.parquet
test ! -e final/estabelecimentos-00.parquet
test ! -e final/estabelecimentos-01.parquet
if [[ "$MES" == 2026-12 ]]; then
  grep -q '^Estabelecimentos: 74791845 registros' Estabelecimentos.log
  test "$(find final -name '*.parquet' | wc -l)" -eq 11
fi
for file in final/*.parquet; do
  stat --format="%n %s bytes" "$file"
  test "$(stat -c %s "$file")" -lt 2147483648
done
