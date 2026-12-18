# syntax=docker/dockerfile:1
# Build the JSP/servlet WAR and deploy it to Tomcat 10.1 (Jakarta EE).
FROM maven:3.9-eclipse-temurin-17 AS build
WORKDIR /build
COPY pom.xml ./
COPY src ./src
RUN --mount=type=cache,target=/root/.m2 mvn -q -DskipTests package

FROM tomcat:10.1-jdk17-temurin-jammy
RUN rm -rf /usr/local/tomcat/webapps/*
COPY --from=build /build/target/medibook.war /usr/local/tomcat/webapps/medibook.war
EXPOSE 8080
