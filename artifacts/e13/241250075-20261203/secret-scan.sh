cd /root/241250075/e13-20261203
{ grep -rInE --exclude-dir=.git --exclude-dir=work --exclude-dir=data \
    '(BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|AKID[0-9A-Z]{16,}|aws_secret_access_key[[:space:]]*=|xox[baprs]-[0-9A-Za-z-]{10,}|gh[pousr]_[0-9A-Za-z]{20,}|-----BEGIN CERTIFICATE-----)' . || true; } \
  | grep -v -E '^\./(labs/e13e14|labs/e11e12)/.*(test|fixture|sample)' > __scan_hits.txt
printf 'secret_scan_hits=%s\n' "$(wc -l < __scan_hits.txt)" ; cat __scan_hits.txt
