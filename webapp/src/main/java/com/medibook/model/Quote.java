package com.medibook.model;
import com.google.gson.annotations.SerializedName;
public class Quote {
    @SerializedName("consultation_fee")
    private double consultationFee;
    @SerializedName("loyalty_discount")
    private double loyaltyDiscount;
    @SerializedName("insurance_plan")
    private String insurancePlan;
    @SerializedName("insurance_covered")
    private double insuranceCovered;
    @SerializedName("booking_fee")
    private double bookingFee;
    private double total;
    public double getConsultationFee() { return consultationFee; }
    public double getLoyaltyDiscount() { return loyaltyDiscount; }
    public String getInsurancePlan() { return insurancePlan; }
    public double getInsuranceCovered() { return insuranceCovered; }
    public double getBookingFee() { return bookingFee; }
    public double getTotal() { return total; }
}