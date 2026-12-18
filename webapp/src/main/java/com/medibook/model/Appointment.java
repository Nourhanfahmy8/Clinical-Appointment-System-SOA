package com.medibook.model;

import com.google.gson.annotations.SerializedName;

/** Canonical appointment object, plus display fields filled in by the JSP app. */
public class Appointment {
    @SerializedName("appointment_id")
    private int appointmentId;
    @SerializedName("patient_id")
    private int patientId;
    @SerializedName("doctor_id")
    private int doctorId;
    @SerializedName("slot_id")
    private int slotId;
    private String reason;
    private String status;
    @SerializedName("created_at")
    private String createdAt;
    @SerializedName("updated_at")
    private String updatedAt;
    private SlotInfo slot;
    private String notification;

    // Display-only fields (the services return IDs; the web app enriches them).
    private String doctorName;
    private String doctorSpecialty;
    private String room;
    private String slotDate;
    private String startTime;
    private String patientName;

    public int getAppointmentId() { return appointmentId; }
    public int getPatientId() { return patientId; }
    public int getDoctorId() { return doctorId; }
    public int getSlotId() { return slotId; }
    public String getReason() { return reason; }
    public String getStatus() { return status; }
    public String getCreatedAt() { return createdAt; }
    public String getUpdatedAt() { return updatedAt; }
    public SlotInfo getSlot() { return slot; }
    public String getNotification() { return notification; }
    public String getDoctorName() { return doctorName; }
    public String getDoctorSpecialty() { return doctorSpecialty; }
    public String getRoom() { return room; }
    public String getSlotDate() { return slotDate; }
    public String getStartTime() { return startTime; }
    public String getPatientName() { return patientName; }

    public void setDoctorName(String doctorName) { this.doctorName = doctorName; }
    public void setDoctorSpecialty(String doctorSpecialty) { this.doctorSpecialty = doctorSpecialty; }
    public void setRoom(String room) { this.room = room; }
    public void setSlotDate(String slotDate) { this.slotDate = slotDate; }
    public void setStartTime(String startTime) { this.startTime = startTime; }
    public void setPatientName(String patientName) { this.patientName = patientName; }

    public static class SlotInfo {
        @SerializedName("slot_id")
        private int slotId;
        @SerializedName("slot_date")
        private String slotDate;
        @SerializedName("start_time")
        private String startTime;

        public int getSlotId() { return slotId; }
        public String getSlotDate() { return slotDate; }
        public String getStartTime() { return startTime; }
    }
}
