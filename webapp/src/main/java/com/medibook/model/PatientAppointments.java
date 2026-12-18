package com.medibook.model;

import java.util.List;

/** Response of Patient GET /api/patients/{id}/appointments (FR-PAT-05). */
public class PatientAppointments {
    private Patient patient;
    private List<Appointment> appointments;

    public Patient getPatient() { return patient; }
    public List<Appointment> getAppointments() { return appointments; }
}
