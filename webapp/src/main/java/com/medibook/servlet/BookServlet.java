package com.medibook.servlet;
import com.google.gson.Gson;
import com.medibook.model.Booking;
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
 * GET /book - redirect to the doctor list.
 * POST /book - book an appointment and render the confirmation page.
 */
@WebServlet("/book")
public class BookServlet extends HttpServlet {
    private final Gson gson = new Gson();
    private static boolean isId(String s) {
        return s != null && s.matches("[1-9]\\d{0,8}");
    }
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        resp.sendRedirect(req.getContextPath() + "/doctors");
    }
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");
        if (!WebUtil.requireLogin(req, resp)) return;
        String doctorId = req.getParameter("doctor_id");
        String slotId = req.getParameter("slot_id");
        if (!isId(doctorId) || !isId(slotId)) {
            WebUtil.showError(req, resp, "Please choose a doctor and a time slot first");
            return;
        }
        String reason = req.getParameter("reason");
        reason = (reason == null) ? "" : reason.trim();
        if (reason.length() > 255) {
            WebUtil.showError(req, resp, "The reason must be at most 255 characters");
            return;
        }
        int patientId = (Integer) req.getSession().getAttribute("patient_id");
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("patient_id", patientId);
        body.put("doctor_id", Integer.parseInt(doctorId));
        body.put("slot_id", Integer.parseInt(slotId));
        body.put("reason", reason);
        try {
            ApiResponse res = ApiClient.post(
                    AppConfig.serviceUrl("appointment.service.url") + "/api/appointments/book",
                    gson.toJson(body));
            if (!res.isOk()) {
                WebUtil.showError(req, resp, res.errorMessage());
                return;
            }
            Booking booking = gson.fromJson(res.getBody(), Booking.class);
            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("booking", booking);
            req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "The Appointment service returned an unexpected response");
        }
    }
}