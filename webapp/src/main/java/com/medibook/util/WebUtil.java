package com.medibook.util;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;

public final class WebUtil {
    public static final String UNAVAILABLE =
            "This service is temporarily unavailable, please try again";
    private WebUtil() {}
    /** Returns false (and redirects to login) if nobody is logged in. */
    public static boolean requireLogin(HttpServletRequest req, HttpServletResponse resp)
            throws IOException {
        HttpSession s = req.getSession(false);
        if (s == null || s.getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login.jsp");
            return false;
        }
        return true;
    }
    public static void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", message);
        req.setAttribute("clinicName", AppConfig.clinicName());
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}