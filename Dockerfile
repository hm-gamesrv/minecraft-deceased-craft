# =================
# Install
# =================
FROM eclipse-temurin:21-jre AS install

RUN apt-get update \
    && apt-get install -y --no-install-recommends unzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN wget -qO ./DeceasedCraft-6.0.zip https://mediafilez.forgecdn.net/files/10354/753/DeceasedCraft_Server_Beta_5.11.22.zip \
    && unzip ./DeceasedCraft-6.0.zip -d . \
    && rm -f ./DeceasedCraft-6.0.zip

RUN java -jar forge-1.20.1-47.4.10-installer.jar --installServer \
    && rm -f /app/mods/default-server-properties-*.jar

# =================
# Modify
# =================
FROM python:3.15.3-slim-trixie AS modify

WORKDIR /app

COPY --from=install ["/app", "/app"]
COPY ["./patch/", "/app"]
COPY ./patch-no-lootr.py "/app"
RUN python patch-no-lootr.py mods/DCTweaks_5.11.22.jar

# ===================
# Runtime
# ===================
FROM eclipse-temurin:21-jre

ENV TZ=Asia/Shanghai

RUN mkdir -p /app && chown 1000:1000 /app

COPY --from=modify --chown=1000:1000 ["/app", "/app"]
COPY --chown=1000:1000 ["./init.sh", "/usr/local/bin/init.sh"]

RUN mkdir -p /app/world && chown 1000:1000 /app/world

EXPOSE 25565/tcp 25575/tcp

VOLUME [ "/app/world" ]

WORKDIR /app
USER 1000:1000
ENTRYPOINT [ "sh", "/usr/local/bin/init.sh" ]
CMD ["bash", "/app/start-server.sh"]
