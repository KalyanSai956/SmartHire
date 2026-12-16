FROM eclipse-temurin:21-jre-jammy
WORKDIR /opt
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL --retry 3 https://languagetool.org/download/LanguageTool-6.6.zip -o lt.zip && unzip -q lt.zip && rm lt.zip
WORKDIR /opt/LanguageTool-6.6
USER 10001
CMD ["java","-Xmx512m","-cp","languagetool-server.jar","org.languagetool.server.HTTPServer","--public","--port","8081"]
