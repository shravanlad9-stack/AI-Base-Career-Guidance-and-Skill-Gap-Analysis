# Multi-stage Dockerfile for CareerAI (Spring Boot 3.5.16 / Java 25)
# Build stage
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /app
COPY pom.xml .
COPY dataset ./dataset
COPY src ./src
RUN mvn -B -DskipTests clean package

# Runtime stage
FROM eclipse-temurin:25-jre
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd -r careerai \
    && useradd -r -g careerai careerai \
    && mkdir -p /app/uploads/resumes /app/models/all-MiniLM-L6-v2 /app/logs /app/results \
    && chown -R careerai:careerai /app

COPY --from=build /app/target/career-guidance-system-1.0.0.jar /app/app.jar
COPY --chown=careerai:careerai results ./results

USER careerai

ENV SPRING_PROFILES_ACTIVE=prod
ENV PORT=8080
ENV UPLOAD_DIRECTORY=/app/uploads/resumes
ENV SBERT_MODEL_PATH=/app/models/all-MiniLM-L6-v2/model.onnx
ENV SBERT_VOCAB_PATH=/app/models/all-MiniLM-L6-v2/vocab.txt

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=45s --retries=3 \
    CMD curl -fsS http://localhost:8080/health || exit 1

ENTRYPOINT ["java", "-XX:+UseContainerSupport", "-XX:MaxRAMPercentage=75.0", "-jar", "/app/app.jar"]
