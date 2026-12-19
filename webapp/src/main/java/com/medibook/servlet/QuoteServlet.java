package com.medibook.servlet;
import com.google.gson.Gson;
import com.medibook.model.Doctor;
import com.medibook.model.Quote;
import com.medibook.model.Slot;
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
 * GET /quote - show the booking summary and price quote for a doctor and slot.
 */
@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {
    private final Gson gson = new Gson();
    private static boolean isId(String s) {
        return s != null && s.matches("[1-9]\\d{0,8}");
    }
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        String doctorId = req.getParameter("doctor_id");
        String slotId = req.getParameter("slot_id");
        if (!isId(doctorId) || !isId(slotId)) {
            WebUtil.showError(req, resp, "Please choose a doctor and a time slot first");
            return;
        }
        int patientId = (Integer) req.getSession().getAttribute("patient_id");
        String doctorUrl = AppConfig.serviceUrl("doctor.service.url");
        try {
            ApiResponse docRes = ApiClient.get(doctorUrl + "/api/doctors/" + doctorId);
            if (!docRes.isOk()) {
                WebUtil.showError(req, resp, docRes.errorMessage());
                return;
            }
            Doctor doctor = gson.fromJson(docRes.getBody(), Doctor.class);
            ApiResponse slotRes = ApiClient.get(doctorUrl + "/api/slots/" + slotId);
            if (!slotRes.isOk()) {
                WebUtil.showError(req, resp, slotRes.errorMessage());
                return;
            }
            Slot slot = gson.fromJson(slotRes.getBody(), Slot.class);
            if (slot.getDoctorId() != doctor.getDoctorId()) {
                WebUtil.showError(req, resp, "This slot does not belong to the chosen doctor");
                return;
            }
            if (!"AVAILABLE".equals(slot.getStatus())) {
                WebUtil.showError(req, resp, "Slot " + slotId + " is already booked");
                return;
            }
            Map<String, Object> body = new LinkedHashMap<>();
            body.put("patient_id", patientId);
            body.put("doctor_id", doctor.getDoctorId());
            ApiResponse quoteRes = ApiClient.post(
                    AppConfig.serviceUrl("billing.service.url") + "/api/billing/quote", gson.toJson(body));
            if (!quoteRes.isOk()) {
                WebUtil.showError(req, resp, quoteRes.errorMessage());
                return;
            }
            Quote quote = gson.fromJson(quoteRes.getBody(), Quote.class);
            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("doctor", doctor);
            req.setAttribute("slot", slot);
            req.setAttribute("quote", quote);
            req.getRequestDispatcher("/book.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "A service returned an unexpected response");
        }
    }
}