package com.medibook.util;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;

public final class ApiClient {
    private static final int TIMEOUT_SECONDS = AppConfig.httpTimeoutSeconds();
    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(TIMEOUT_SECONDS))
            .build();

    private ApiClient() {}

    /** Thrown when the service is down or times out. */
    public static class ServiceUnavailableException extends Exception {
        public ServiceUnavailableException(String msg, Throwable cause) {
            super(msg, cause);
        }
    }

    public static class ApiResponse {
        private final int status;
        private final String body;

        ApiResponse(int status, String body) {
            this.status = status;
            this.body = body;
        }

        public int getStatus() { return status; }
        public String getBody() { return body; }
        public boolean isOk() { return status >= 200 && status < 300; }

        /** Reads {"error": {"message": "..."}} from the service. */
        public String errorMessage() {
            try {
                JsonObject o = JsonParser.parseString(body).getAsJsonObject();
                return o.getAsJsonObject("error").get("message").getAsString();
            } catch (Exception e) {
                return "Unexpected response from the service (HTTP " + status + ")";
            }
        }
    }

    public static ApiResponse get(String url) throws ServiceUnavailableException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(TIMEOUT_SECONDS))
                .header("Accept", "application/json")
                .GET()
                .build();
        return send(req, url);
    }

    public static ApiResponse post(String url, String json) throws ServiceUnavailableException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(TIMEOUT_SECONDS))
                .header("Accept", "application/json")
                .header("Content-Type", "application/json; charset=UTF-8")
                .POST(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8))
                .build();
        return send(req, url);
    }

    public static ApiResponse put(String url) throws ServiceUnavailableException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(TIMEOUT_SECONDS))
                .header("Accept", "application/json")
                .PUT(HttpRequest.BodyPublishers.noBody())
                .build();
        return send(req, url);
    }

    public static ApiResponse put(String url, String json) throws ServiceUnavailableException {
        HttpRequest req = HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(TIMEOUT_SECONDS))
                .header("Accept", "application/json")
                .header("Content-Type", "application/json; charset=UTF-8")
                .PUT(HttpRequest.BodyPublishers.ofString(json, StandardCharsets.UTF_8))
                .build();
        return send(req, url);
    }

    private static ApiResponse send(HttpRequest req, String url)
            throws ServiceUnavailableException {
        try {
            HttpResponse<String> res = CLIENT.send(req,
                    HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            return new ApiResponse(res.statusCode(), res.body());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new ServiceUnavailableException("Interrupted", e);
        } catch (IOException e) {
            throw new ServiceUnavailableException("Service unreachable: " + url, e);
        }
    }
}
