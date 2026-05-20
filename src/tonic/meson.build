configure_file(
  input:        'tonic.in',
  output:       'tonic',
  configuration: conf,
  install:      true,
  install_dir:  bindir,
  install_mode: 'r-xr-xr-x',
)

configure_file(
  input:         'const.py.in',
  output:        'const.py',
  configuration: py_conf,
  install:       true,
  install_dir:   moduledir,
)

python.install_sources(
  files(
    '__init__.py',
    'application.py',
    'logging_setup.py',
    'main.py',
    'window.py',
    'practice_view.py',
    'stats_view.py',
  ),
  subdir: meson.project_name(),
)

python.install_sources(
  files(
    'audio/__init__.py',
    'audio/exercises.py',
    'audio/synth.py',
    'audio/theory.py',
  ),
  subdir: meson.project_name() / 'audio',
)

python.install_sources(
  files(
    'progress/__init__.py',
    'progress/session.py',
    'progress/store.py',
  ),
  subdir: meson.project_name() / 'progress',
)
