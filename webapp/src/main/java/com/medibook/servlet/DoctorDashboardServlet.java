package com.medibook.servlet;

import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.medibook.model.Appointment;
import com.medibook.model.Doctor;
import com.medibook.model.Patient;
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
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.List;

/**
 * GET /doctor - show one doctor's appointments for a date and completion actions.
 */
@WebServlet("/doctor")
public class DoctorDashboardServlet extends HttpServlet {
    private static final Type DOCTOR_LIST = new TypeToken<List<Doctor>>() {}.getType();
    private static final Type APPOINTMENT_LIST =
            new TypeToken<List<Appointment>>() {}.getType();
    private final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;

        String doctorBase = AppConfig.serviceUrl("doctor.service.url");
        String appointmentBase = AppConfig.serviceUrl("appointment.service.url");
        String patientBase = AppConfig.serviceUrl("patient.service.url");

        try {
            ApiResponse doctorsRes = ApiClient.get(doctorBase + "/api/doctors");
            if (!doctorsRes.isOk()) {
                WebUtil.showError(req, resp, doctorsRes.errorMessage());
                return;
            }
            List<Doctor> doctors = gson.fromJson(doctorsRes.getBody(), DOCTOR_LIST);
            if (doctors == null || doctors.isEmpty()) {
                WebUtil.showError(req, resp, "No doctors are available right now");
                return;
            }

            String doctorParam = req.getParameter("doctor_id");
            Doctor selectedDoctor = null;
            if (doctorParam != null && !doctorParam.isBlank()) {
                if (!WebUtil.isPositiveId(doctorParam)) {
                    WebUtil.showError(req, resp, "Please choose a valid doctor");
                    return;
                }
                int doctorId = Integer.parseInt(doctorParam);
                for (Doctor doctor : doctors) {
                    if (doctor.getDoctorId() == doctorId) {
                        selectedDoctor = doctor;
                        break;
                    }
                }
                if (selectedDoctor == null) {
                    WebUtil.showError(req, resp, "That doctor was not found");
                    return;
                }
            } else {
                selectedDoctor = doctors.get(0);
            }

            String date = req.getParameter("date");
            if (date == null || date.isBlank()) {
                date = LocalDate.now().toString();
            } else {
                try {
                    LocalDate.parse(date);
                } catch (DateTimeParseException e) {
                    WebUtil.showError(req, resp, "Date must be in the format YYYY-MM-DD");
                    return;
                }
            }

            String listUrl = appointmentBase + "/api/appointments?doctor_id="
                    + selectedDoctor.getDoctorId() + "&date="
                    + URLEncoder.encode(date, StandardCharsets.UTF_8);
            ApiResponse listRes = ApiClient.get(listUrl);
            if (!listRes.isOk()) {
                WebUtil.showError(req, resp, listRes.errorMessage());
                return;
            }
            List<Appointment> appointments = gson.fromJson(listRes.getBody(), APPOINTMENT_LIST);
            if (appointments == null) {
                WebUtil.showError(req, resp, "The Appointment service returned an unexpected response");
                return;
            }

            for (Appointment appointment : appointments) {
                if (appointment.getSlot() != null) {
                    appointment.setSlotDate(appointment.getSlot().getSlotDate());
                    appointment.setStartTime(appointment.getSlot().getStartTime());
                } else {
                    ApiResponse slotRes = ApiClient.get(
                            doctorBase + "/api/slots/" + appointment.getSlotId());
                    if (!slotRes.isOk()) {
                        WebUtil.showError(req, resp, slotRes.errorMessage());
                        return;
                    }
                    Slot slot = gson.fromJson(slotRes.getBody(), Slot.class);
                    appointment.setSlotDate(slot.getSlotDate());
                    appointment.setStartTime(slot.getStartTime());
                }

                ApiResponse patientRes = ApiClient.get(
                        patientBase + "/api/patients/" + appointment.getPatientId());
                if (patientRes.getStatus() == 404) {
                    appointment.setPatientName("Patient #" + appointment.getPatientId());
                } else if (!patientRes.isOk()) {
                    WebUtil.showError(req, resp, patientRes.errorMessage());
                    return;
                } else {
                    Patient patient = gson.fromJson(patientRes.getBody(), Patient.class);
                    appointment.setPatientName(patient.getName());
                }
            }

            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("doctors", doctors);
            req.setAttribute("selectedDoctorId", selectedDoctor.getDoctorId());
            req.setAttribute("selectedDate", date);
            req.setAttribute("appointments", appointments);
            req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, "A service returned an unexpected response");
        }
    }
}
