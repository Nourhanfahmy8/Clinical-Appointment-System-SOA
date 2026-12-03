package com.medibook.util;
import java.io.InputStream;
import java.util.Properties;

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
    public static String clinicName() {
        return "MediBook-" + get("team.number");
    }
}