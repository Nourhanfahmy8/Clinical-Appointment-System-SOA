package com.medibook.servlet;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.medibook.model.Appointment;
import com.medibook.model.Doctor;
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
import java.lang.reflect.Type;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
/**
 * GET /slots - show a doctor's available slots; optionally prepare a reschedule.
 */
@WebServlet("/slots")
public class SlotServlet extends HttpServlet {
    private static final Type SLOT_LIST = new TypeToken<List<Slot>>() {}.getType();
    private final Gson gson = new Gson();
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        String doctorId = req.getParameter("doctor_id");
        if (doctorId == null || !doctorId.matches("[1-9]\\d{0,8}")) {
            WebUtil.showError(req, resp, "Please choose a doctor first");
            return;
        }
        String date = req.getParameter("date");
        if (date != null && !date.isEmpty() && !date.matches("\\d{4}-\\d{2}-\\d{2}")) {
            WebUtil.showError(req, resp, "Date must be in the format YYYY-MM-DD");
            return;
        }
        String rescheduleId = req.getParameter("reschedule");
        if (rescheduleId != null && !rescheduleId.isEmpty()
                && !WebUtil.isPositiveId(rescheduleId)) {
            WebUtil.showError(req, resp, "Please choose a valid appointment to reschedule");
            return;
        }
        String base = AppConfig.serviceUrl("doctor.service.url");
        try {
            if (rescheduleId != null && !rescheduleId.isEmpty()) {
                ApiResponse appointmentRes = ApiClient.get(
                        AppConfig.serviceUrl("appointment.service.url")
                                + "/api/appointments/" + rescheduleId);
                if (!appointmentRes.isOk()) {
                    WebUtil.showError(req, resp, appointmentRes.errorMessage());
                    return;
                }
                Appointment appointment =
                        gson.fromJson(appointmentRes.getBody(), Appointment.class);
                int patientId = (Integer) req.getSession().getAttribute("patient_id");
                if (appointment.getPatientId() != patientId) {
                    WebUtil.showError(req, resp, "That appointment does not belong to you");
                    return;
                }
                if (appointment.getDoctorId() != Integer.parseInt(doctorId)) {
                    WebUtil.showError(req, resp,
                            "The new time must be with the same doctor");
                    return;
                }
                if (!"CONFIRMED".equals(appointment.getStatus())) {
                    WebUtil.showError(req, resp,
                            "Only a confirmed appointment can be rescheduled");
                    return;
                }
                req.setAttribute("rescheduleAppointmentId", appointment.getAppointmentId());
            }

            ApiResponse docRes = ApiClient.get(base + "/api/doctors/" + doctorId);
            if (!docRes.isOk()) {
                WebUtil.showError(req, resp, docRes.errorMessage());
                return;
            }
            Doctor doctor = gson.fromJson(docRes.getBody(), Doctor.class);
            String url = base + "/api/doctors/" + doctorId + "/slots";
            if (date != null && !date.isEmpty()) url += "?date=" + date;
            ApiResponse slotRes = ApiClient.get(url);
            if (!slotRes.isOk()) {
                WebUtil.showError(req, resp, slotRes.errorMessage());
                return;
            }
            List<Slot> slots = gson.fromJson(slotRes.getBody(), SLOT_LIST);
            Map<String, List<Slot>> slotsByDate = new LinkedHashMap<>();
            for (Slot s : slots) {
                slotsByDate.computeIfAbsent(s.getSlotDate(), k -> new ArrayList<>()).add(s);
            }
            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("doctor", doctor);
            req.setAttribute("slotsByDate", slotsByDate);
            req.setAttribute("selectedDate", date == null ? "" : date);
            req.getRequestDispatcher("/slots.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        }
    }
}