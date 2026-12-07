FROM amazoncorretto:17-alpine-jdk AS runtime
RUN jlink \
    --add-modules java.se,jdk.unsupported,jdk.crypto.ec,jdk.management,jdk.zipfs \
    --strip-java-debug-attributes --no-header-files --no-man-pages --compress=2 \
    --output /opt/java

FROM alpine:3.22
RUN apk add --no-cache libstdc++ zlib
COPY --from=runtime /opt/java /opt/java
WORKDIR /app
COPY target/sentiment-1.0.0.jar /app/service.jar
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["/opt/java/bin/java","-Xms48m","-Xmx128m","-jar","/app/service.jar"]
