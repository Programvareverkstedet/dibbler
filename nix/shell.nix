{
  mkShell,
  python,
  ruff,
  uv,
}:

mkShell {
  packages = [
    ruff
    uv
    (python.withPackages (ps: with ps; [
      # brother-ql
      # matplotlib
      psycopg
      # python-barcode
      sqlalchemy
    ]))
  ];
}
