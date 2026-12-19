package com.medibook.servlet;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.medibook.model.Doctor;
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
import java.util.List;
import java.util.Set;
import java.util.TreeSet;

/**
 * GET /doctors - list doctors, optionally filtered by specialty.
 */
@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {
    private static final Type DOCTOR_LIST = new TypeToken<List<Doctor>>() {}.getType();
    private final Gson gson = new Gson();
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        if (!WebUtil.requireLogin(req, resp)) return;
        String specialty = req.getParameter("specialty");
        if (specialty != null) specialty = specialty.trim();
        String base = AppConfig.serviceUrl("doctor.service.url") + "/api/doctors";
        try {
            ApiResponse all = ApiClient.get(base);
            if (!all.isOk()) {
                WebUtil.showError(req, resp, all.errorMessage());
                return;
            }
            List<Doctor> allDoctors = gson.fromJson(all.getBody(), DOCTOR_LIST);
            Set<String> specialties = new TreeSet<>();
            for (Doctor d : allDoctors) specialties.add(d.getSpecialty());
            List<Doctor> shown = allDoctors;
            if (specialty != null && !specialty.isEmpty()) {
                ApiResponse filtered = ApiClient.get(
                        base + "?specialty=" + URLEncoder.encode(specialty, StandardCharsets.UTF_8));
                if (!filtered.isOk()) {
                    WebUtil.showError(req, resp, filtered.errorMessage());
                    return;
                }
                shown = gson.fromJson(filtered.getBody(), DOCTOR_LIST);
            }
            req.setAttribute("pageReady", true);
            req.setAttribute("clinicName", AppConfig.clinicName());
            req.setAttribute("doctors", shown);
            req.setAttribute("specialties", specialties);
            req.setAttribute("selectedSpecialty", specialty == null ? "" : specialty);
            req.getRequestDispatcher("/index.jsp").forward(req, resp);
        } catch (ServiceUnavailableException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        } catch (RuntimeException e) {
            WebUtil.showError(req, resp, WebUtil.UNAVAILABLE);
        }
    }
}