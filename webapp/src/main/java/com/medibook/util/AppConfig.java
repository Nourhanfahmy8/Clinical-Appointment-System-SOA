package com.medibook.util;
import java.io.InputStream;
import java.util.Properties;

/**
 * Reads config.properties.
 *
 * T is stored once (team.number); every other team value from PRD section 10
 * is derived here so the clinic name, booking fee and loyalty threshold can
 * never disagree with T.
 */
public final class AppConfig {
    private static final Properties PROPS = new Properties();
    static {
        try (InputStream in = AppConfig.class.getClassLoader()
                .getResourceAsStream("config.properties")) {
            PROPS.load(in);
        } catch (Exception e) {
            throw new ExceptionInInitializerError(e);
        }
    }
    private AppConfig() {}
    public static String get(String key) {
        return PROPS.getProperty(key);
    }

    /**
     * Service URLs come from config.properties locally, but Docker passes
     * PATIENT_SERVICE_URL, DOCTOR_SERVICE_URL, ... so the containers can use
     * their compose service names instead of 127.0.0.1.
     */
    public static String serviceUrl(String key) {
        String envName = key.toUpperCase().replace('.', '_');
        String fromEnv = System.getenv(envName);
        return (fromEnv == null || fromEnv.isBlank()) ? get(key) : fromEnv;
    }
    public static int teamNumber() {
        return Integer.parseInt(get("team.number").trim());
    }
    public static String clinicName() {
        return "MediBook-" + teamNumber();
    }
    public static double bookingFee() {
        return 20 + teamNumber();
    }
    public static int loyaltyThreshold() {
        return 3 + (teamNumber() % 3);
    }
    public static int loyaltyDiscountPercent() {
        return 10;
    }
    public static int httpTimeoutSeconds() {
        return Integer.parseInt(get("http.timeout.seconds").trim());
    }
}
