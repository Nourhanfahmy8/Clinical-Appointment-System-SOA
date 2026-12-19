package com.medibook.servlet;

import com.google.gson.Gson;
import com.medibook.model.Appointment;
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
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * GET /reschedule - redirect to the patient's appointments.
 * POST /reschedule - move one of the logged-in patient's appointments to a new slot.
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/my-appointments");
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        String appointmentId = req.getParameter("appointment_id");
        String newSlotId = req.getParameter("new_slot_id");
        if (!WebUtil.isPositiveId(appointmentId) || !WebUtil.isPositiveId(newSlotId)) {
            WebUtil.showError(req, resp, "Please choose an appointment and a new time");
            return;
        }

        int patientId = (Integer) req.getSession().getAttribute("patient_id");
        String base = AppConfig.serviceUrl("appointment.service.url");
        try {
            ApiResponse appointmentRes =
                    ApiClient.get(base + "/api/appointments/" + appointmentId);
            if (!appointmentRes.isOk()) {
                WebUtil.showError(req, resp, appointmentRes.errorMessage());
                return;
            }
            Appointment appointment = gson.fromJson(appointmentRes.getBody(), Appointment.class);
            if (appointment.getPatientId() != patientId) {
                WebUtil.showError(req, resp, "That appointment does not belong to you");
                return;
            }

            Map<String, Object> body = new LinkedHashMap<>();
            body.put("new_slot_id", Integer.parseInt(newSlotId));
            ApiResponse result = ApiClient.put(
                    base + "/api/appointments/" + appointmentId + "/reschedule",
                    gson.toJson(body));
            if (!result.isOk()) {
                WebUtil.showError(req, resp, result.errorMessage());
                return;
            }

            Appointment updated = gson.fromJson(result.getBody(), Appointment.class);
            String target = req.getContextPath() + "/my-appointments?rescheduled=1";
            if ("FAILED".equals(updated.getNotification())) {
                target += "&notified=0";
            }
            resp.sendRedirect(target);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "The Appointment service returned an unexpected response");
        }
    }
}
