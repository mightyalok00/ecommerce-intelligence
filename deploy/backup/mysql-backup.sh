#!/usr/bin/env bash
# Run on a trusted backup host with MySQL client, GnuPG and flock.
set -euo pipefail
umask 077
: "${MYSQL_BACKUP_CNF:?Set path to restricted MySQL client option file}"
: "${BACKUP_KEY_FILE:?Set path to GPG passphrase file}"
: "${BACKUP_DIR:?Set absolute backup directory}"
: "${BACKUP_DATABASE:=ecommerce_intelligence}"
: "${BACKUP_RETENTION_DAYS:=30}"
[[ "$BACKUP_DATABASE" =~ ^[a-zA-Z0-9_]+$ ]]
[[ "$BACKUP_RETENTION_DAYS" =~ ^[1-9][0-9]{0,2}$ ]]
[[ "$BACKUP_DIR" = /* && "$BACKUP_DIR" != / ]]
test -s "$MYSQL_BACKUP_CNF"
test -s "$BACKUP_KEY_FILE"
for secret in "$MYSQL_BACKUP_CNF" "$BACKUP_KEY_FILE"; do
    test "$(stat -c '%a' "$secret")" = 600
done
mkdir -p -- "$BACKUP_DIR"
chmod 700 -- "$BACKUP_DIR"
exec 9>"$BACKUP_DIR/.backup.lock"
flock -n 9
stamp=$(date -u +%Y%m%dT%H%M%SZ)
target="$BACKUP_DIR/$BACKUP_DATABASE-$stamp.sql.gz.gpg"
test ! -e "$target"
temp=$(mktemp -d "$BACKUP_DIR/.partial.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
mysqldump --defaults-extra-file="$MYSQL_BACKUP_CNF" --single-transaction --quick --no-tablespaces "$BACKUP_DATABASE" |
    gzip -c |
    gpg --batch --yes --pinentry-mode loopback --passphrase-file "$BACKUP_KEY_FILE" --symmetric --cipher-algo AES256 --output "$temp/backup.gpg"
gpg --batch --pinentry-mode loopback --passphrase-file "$BACKUP_KEY_FILE" --decrypt "$temp/backup.gpg" | gzip -t
mv -- "$temp/backup.gpg" "$target"
(cd "$BACKUP_DIR" && sha256sum "$(basename "$target")" > "$(basename "$target").sha256")
# Prune only this database's completed backup pairs, after successful verification.
while IFS= read -r -d '' expired; do
    rm -- "$expired" "$expired.sha256"
done < <(find "$BACKUP_DIR" -maxdepth 1 -type f -name "$BACKUP_DATABASE-????????T??????Z.sql.gz.gpg" -mtime "+$BACKUP_RETENTION_DAYS" -print0)
printf 'Encrypted backup verified: %s\n' "$target"
