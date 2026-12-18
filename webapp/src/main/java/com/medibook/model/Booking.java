package com.medibook.model;
import com.google.gson.annotations.SerializedName;
public class Booking {
    @SerializedName("appointment_id")
    private int appointmentId;
    private String status;
    private DoctorInfo doctor;
    private SlotInfo slot;
    private InvoiceInfo invoice;
    private String notification;
    public int getAppointmentId() { return appointmentId; }
    public String getStatus() { return status; }
    public DoctorInfo getDoctor() { return doctor; }
    public SlotInfo getSlot() { return slot; }
    public InvoiceInfo getInvoice() { return invoice; }
    public String getNotification() { return notification; }
    public static class DoctorInfo {
        private String name;
        private String room;
        public String getName() { return name; }
        public String getRoom() { return room; }
    }
    public static class SlotInfo {
        @SerializedName("slot_date")
        private String slotDate;
        @SerializedName("start_time")
        private String startTime;
        public String getSlotDate() { return slotDate; }
        public String getStartTime() { return startTime; }
    }
    public static class InvoiceInfo {
        private double total;
        @SerializedName("insurance_covered")
        private double insuranceCovered;
        @SerializedName("booking_fee")
        private double bookingFee;
        public double getTotal() { return total; }
        public double getInsuranceCovered() { return insuranceCovered; }
        public double getBookingFee() { return bookingFee; }
    }
}