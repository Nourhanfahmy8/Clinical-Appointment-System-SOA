package com.medibook.model;

import com.google.gson.annotations.SerializedName;

/** The subset of the Patient service profile the dashboard needs. */
public class Patient {
    @SerializedName("patient_id")
    private int patientId;
    @SerializedName("id")
    private int id;
    private String name;

    public int getPatientId() { return patientId != 0 ? patientId : id; }
    public String getName() { return name; }
}
