package com.medibook.servlet;

import com.google.gson.Gson;
import com.medibook.model.Appointment;
import com.medibook.model.Doctor;
import com.medibook.model.PatientAppointments;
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
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * GET /my-appointments - show the logged-in patient's profile, appointments, and actions.
 */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        int patientId = (Integer) req.getSession().getAttribute("patient_id");
        String patientBase = AppConfig.serviceUrl("patient.service.url");
        String doctorBase = AppConfig.serviceUrl("doctor.service.url");

        try {
            // FR-PAT-05 combines the profile with the patient's appointments.
            ApiResponse listRes = ApiClient.get(
                    patientBase + "/api/patients/" + patientId + "/appointments");
            if (!listRes.isOk()) {
                WebUtil.showError(req, resp, listRes.errorMessage());
                return;
            }
            PatientAppointments result =
                    gson.fromJson(listRes.getBody(), PatientAppointments.class);
            List<Appointment> appointments = result == null || result.getAppointments() == null
                    ? new ArrayList<>() : result.getAppointments();

            Map<Integer, Doctor> doctors = new HashMap<>();
            Map<Integer, Slot> slots = new HashMap<>();
            for (Appointment appointment : appointments) {
                Doctor doctor = doctors.get(appointment.getDoctorId());
                if (doctor == null) {
                    ApiResponse doctorRes = ApiClient.get(
                            doctorBase + "/api/doctors/" + appointment.getDoctorId());
                    if (!doctorRes.isOk()) {
                        WebUtil.showError(req, resp, doctorRes.errorMessage());
                        return;
                    }
                    doctor = gson.fromJson(doctorRes.getBody(), Doctor.class);
                    doctors.put(appointment.getDoctorId(), doctor);
                }
                appointment.setDoctorName(doctor.getName());
                appointment.setDoctorSpecialty(doctor.getSpecialty());
                appointment.setRoom(doctor.getRoom());

                Slot slot = slots.get(appointment.getSlotId());
                if (slot == null) {
                    ApiResponse slotRes = ApiClient.get(
                            doctorBase + "/api/slots/" + appointment.getSlotId());
                    if (!slotRes.isOk()) {
                        WebUtil.showError(req, resp, slotRes.errorMessage());
                        return;
                    }
                    slot = gson.fromJson(slotRes.getBody(), Slot.class);
                    slots.put(appointment.getSlotId(), slot);
                }
                appointment.setSlotDate(slot.getSlotDate());
                appointment.setStartTime(slot.getStartTime());
            }

            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("appointments", appointments);
            req.getRequestDispatcher("/my-appointments.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "A service returned an unexpected response");
        }
    }
}
