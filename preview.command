#!/bin/zsh
set -eu
cd "${0:A:h}"
if [[ ! -x .venv/bin/python ]]; then
  print -u2 'Подготовьте окружение .venv по инструкции README.md.'
  exit 1
fi
if /usr/bin/curl --noproxy '*' -fsSD - --max-time 2 'http://127.0.0.1:8769/api/catalog?lang=ru' 2>/dev/null | /usr/bin/grep -qi '^X-Toodles-Preview: 1'; then
  print 'Экспериментальное демо уже работает. Откройте http://127.0.0.1:8769/'
  exit 0
fi
print 'Откройте http://127.0.0.1:8769/ после появления сообщения Running.'
print 'Оставьте это окно открытым. Для остановки нажмите Ctrl+C.'
exec .venv/bin/python -B -m benchmarks.preview20
