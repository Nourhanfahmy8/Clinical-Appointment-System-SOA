package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiClient.ApiResponse;
import com.medibook.util.ApiClient.ServiceUnavailableException;
import com.medibook.util.AppConfig;
import com.medibook.util.WebUtil;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * GET /login - show the login form or redirect a signed-in patient.
 * POST /login - authenticate through the Patient service and create a session.
 */
@WebServlet("/login")
public class LoginServlet extends HttpServlet {
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession existing = req.getSession(false);
        if (existing != null && existing.getAttribute("patient_id") != null) {
            resp.sendRedirect(req.getContextPath() + "/doctors");
            return;
        }
        HttpSession session = existing;
        if (session != null) {
            req.setAttribute("notice", session.getAttribute("notice"));
            session.removeAttribute("notice");
        }
        req.setAttribute("clinicName", AppConfig.clinicName());
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String email = req.getParameter("email") == null ? "" : req.getParameter("email").trim();
        String password = req.getParameter("password") == null ? "" : req.getParameter("password");
        Map<String, String> body = new LinkedHashMap<>();
        body.put("email", email);
        body.put("password", password);

        try {
            ApiResponse result = ApiClient.post(AppConfig.serviceUrl("patient.service.url")
                    + "/api/patients/login", gson.toJson(body));
            if (result.getStatus() == 200) {
                JsonObject patient = JsonParser.parseString(result.getBody()).getAsJsonObject();
                HttpSession session = req.getSession(true);
                req.changeSessionId();
                session.setAttribute("patient_id", patient.get("patient_id").getAsInt());
                session.setAttribute("patient_name", patient.get("name").getAsString());
                resp.sendRedirect(req.getContextPath() + "/doctors");
                return;
            }
            req.setAttribute("authError", result.errorMessage());
        } catch (ServiceUnavailableException e) {
            req.setAttribute("authError", WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            req.setAttribute("authError", "The Patient service returned an unexpected response.");
        }
        req.setAttribute("clinicName", AppConfig.clinicName());
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }
}
