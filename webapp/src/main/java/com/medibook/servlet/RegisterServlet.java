package com.medibook.servlet;

import com.google.gson.Gson;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiClient.ApiResponse;
import com.medibook.util.ApiClient.ServiceUnavailableException;
import com.medibook.util.AppConfig;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.LinkedHashMap;
import java.util.Map;

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setAttribute("clinicName", AppConfig.clinicName());
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        String name = value(req, "name");
        String email = value(req, "email").toLowerCase();
        String phone = value(req, "phone");
        String password = req.getParameter("password");
        String plan = value(req, "insurance_plan_code");

        Map<String, Object> body = new LinkedHashMap<>();
        body.put("name", name);
        body.put("email", email);
        body.put("phone", phone);
        body.put("password", password == null ? "" : password);
        body.put("insurance_plan_code", plan.isEmpty() ? null : plan);

        try {
            ApiResponse result = ApiClient.post(AppConfig.get("patient.service.url")
                    + "/api/patients/register", gson.toJson(body));
            if (result.getStatus() == 201) {
                req.getSession().setAttribute("notice", "Your account is ready. Please log in.");
                resp.sendRedirect(req.getContextPath() + "/login");
                return;
            }
            req.setAttribute("authError", result.errorMessage());
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("name", name);
            req.setAttribute("email", email);
            req.setAttribute("phone", phone);
            req.setAttribute("insurancePlan", plan);
            req.getRequestDispatcher("/register.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            req.setAttribute("authError", "The Patient service is temporarily unavailable. Please try again.");
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.getRequestDispatcher("/register.jsp").forward(req, resp);
        }
    }

    private static String value(HttpServletRequest req, String key) {
        String value = req.getParameter(key);
        return value == null ? "" : value.trim();
    }
}
