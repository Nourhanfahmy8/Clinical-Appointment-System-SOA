package com.medibook.servlet;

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
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/**
 * GET /complete - redirect to the doctor dashboard.
 * POST /complete - mark a confirmed appointment as completed.
 */
@WebServlet("/complete")
public class CompleteServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/doctor");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        String appointmentId = req.getParameter("appointment_id");
        if (!WebUtil.isPositiveId(appointmentId)) {
            WebUtil.showError(req, resp, "Please choose an appointment to complete");
            return;
        }

        String base = AppConfig.serviceUrl("appointment.service.url");
        try {
            ApiResponse result = ApiClient.put(
                    base + "/api/appointments/" + appointmentId + "/complete");
            if (!result.isOk()) {
                WebUtil.showError(req, resp, result.errorMessage());
                return;
            }

            StringBuilder target = new StringBuilder(req.getContextPath())
                    .append("/doctor?completed=1");
            String doctorId = req.getParameter("doctor_id");
            String date = req.getParameter("date");
            if (WebUtil.isPositiveId(doctorId)) {
                target.append("&doctor_id=").append(doctorId);
            }
            if (date != null && date.matches("\\d{4}-\\d{2}-\\d{2}")) {
                target.append("&date=")
                        .append(URLEncoder.encode(date, StandardCharsets.UTF_8));
            }
            resp.sendRedirect(target.toString());
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "The Appointment service returned an unexpected response");
        }
    }
}
