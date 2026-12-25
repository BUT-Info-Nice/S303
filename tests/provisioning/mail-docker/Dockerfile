FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONPATH=/opt/s303

RUN printf '%s\n' \
      'postfix postfix/main_mailer_type select Local only' \
      'postfix postfix/mailname string webclient.fr' \
      | debconf-set-selections \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
       python3 postfix dovecot-core dovecot-imapd dovecot-pop3d ssl-cert ca-certificates \
    && make-ssl-cert generate-default-snakeoil --force-overwrite \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/s303
COPY sae_provision/ /opt/s303/sae_provision/
COPY tests/provisioning/test_mail_acceptance.py /opt/s303/tests/provisioning/test_mail_acceptance.py
COPY tests/provisioning/mail-docker/entrypoint.py /opt/s303/tests/provisioning/mail-docker/entrypoint.py

# Deliberately no EXPOSE and no published host ports: all SMTP/IMAP tests stay
# on the container loopback and cannot receive or relay external mail.
ENTRYPOINT ["python3", "/opt/s303/tests/provisioning/mail-docker/entrypoint.py"]
