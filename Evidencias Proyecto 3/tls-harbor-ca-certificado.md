# Evidencia - Certificado TLS y confianza de Harbor

Este registro resume los comandos y resultados compartidos para preparar y validar la conexión HTTPS a Harbor. La creación de la CA y las pruebas se realizaron desde el host `antonio-MINI-S`; Harbor está en la VM `harbor-cosign`, accesible en `192.168.122.50`.

## Emisión de la CA y el certificado de servidor

La CA local se creó en `~/.config/pin-harbor-pki`, con permisos restrictivos en el directorio y una clave privada cifrada:

```bash
umask 077
mkdir -p "$HOME/.config/pin-harbor-pki"
chmod 700 "$HOME/.config/pin-harbor-pki"
cd "$HOME/.config/pin-harbor-pki"

openssl genrsa -aes256 -out ca.key 4096
openssl req -x509 -new -sha512 -days 3650 \
  -key ca.key -out ca.crt \
  -subj "/CN=PIN Harbor Local CA" \
  -addext "basicConstraints=critical,CA:TRUE" \
  -addext "keyUsage=critical,keyCertSign,cRLSign"
```

El certificado de servidor se firmó para `harbor.test`. Sus extensiones incluyen `serverAuth` y SAN para el nombre DNS y la IP de la VM:

```bash
cat > harbor.test.ext <<'EOF'
authorityKeyIdentifier = keyid,issuer
subjectKeyIdentifier = hash
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:harbor.test,IP:192.168.122.50
EOF

openssl x509 -req -sha512 -days 825 \
  -in /tmp/opencode/harbor.test.csr \
  -CA ca.crt -CAkey ca.key -CAcreateserial \
  -extfile harbor.test.ext -out harbor.test.crt
```

La cadena y los atributos del certificado se comprobaron con:

```bash
openssl verify -CAfile ca.crt harbor.test.crt
openssl x509 -in harbor.test.crt -noout -subject -issuer -dates -ext subjectAltName
```

La salida registrada fue:

```text
harbor.test.crt: OK
subject=CN=harbor.test
issuer=CN=PIN Harbor Local CA
DNS:harbor.test, IP Address:192.168.122.50
```

El certificado de servidor tenía vigencia desde el 8 de diciembre de 2026 hasta el 12 de marzo de 2029. La clave privada de la CA (`ca.key`) no se copió al registro.

## Configuración de HTTPS en la VM

La captura [`tls-harbor-yml-config.png`](tls-harbor-yml-config.png) muestra el bloque HTTPS del archivo `/opt/harbor-installers/v2.15.5/harbor/harbor.yml` en la VM `harbor-cosign`: Harbor usa el puerto `443` y tiene configuradas las rutas `/data/cert/harbor.test.crt` y `/data/cert/harbor.test.key` para el certificado y su clave privada. El puerto HTTP permanece en `8080`.

## Instalación de la CA de confianza en el host

La CA pública se agregó a la confianza del sistema y de Docker **en el host**:

```bash
sudo install -D -m 0644 \
  "$HOME/.config/pin-harbor-pki/ca.crt" \
  /usr/local/share/ca-certificates/pin-harbor-local-ca.crt

sudo install -D -m 0644 \
  "$HOME/.config/pin-harbor-pki/ca.crt" \
  /etc/docker/certs.d/harbor.test/ca.crt

sudo update-ca-certificates
```

`update-ca-certificates` terminó con `1 added, 0 removed`, lo que confirma que la CA se agregó a la confianza del sistema.

## Comprobaciones HTTPS

Primero se validó HTTPS indicando explícitamente la CA:

```bash
curl --noproxy '*' --connect-timeout 5 --max-time 10 \
  --resolve harbor.test:443:192.168.122.50 \
  --cacert "$HOME/.config/pin-harbor-pki/ca.crt" \
  -sS -o /dev/null -w 'HTTPS con CA: HTTP %{http_code}\n' \
  https://harbor.test/api/v2.0/health
```

Después de instalar la CA en la confianza del sistema, el `curl` sin `--cacert` también devolvió HTTP `200`. El `docker login` y el `docker pull` por digest completaron correctamente usando HTTPS.

## Alcance de esta evidencia

Esta evidencia comprende la creación de la CA local, la emisión y validación del certificado para `harbor.test`, la configuración de sus rutas en Harbor, la instalación de la CA de confianza en el host y las comprobaciones del endpoint HTTPS desde ese host.
