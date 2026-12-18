<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/></c:if>
<c:set var="pageTitle" value="Confirm booking"/>
<c:set var="activePage" value="doctors"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Step 3 of 3</span>
        <h1>Confirm your booking</h1>
        <p class="lede">Check the details and the price breakdown before you confirm. Nothing is booked yet.</p>
    </div>
    <a class="btn btn-ghost" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}">Choose another time</a>
</div>

<div class="card">
    <div class="summary-grid">
        <div class="summary-item">
            <span>Doctor</span>
            <strong><c:out value="${doctor.name}"/></strong>
        </div>
        <div class="summary-item">
            <span>Specialty</span>
            <strong><c:out value="${doctor.specialty}"/></strong>
        </div>
        <div class="summary-item">
            <span>Room</span>
            <strong><c:out value="${doctor.room}"/></strong>
        </div>
        <div class="summary-item">
            <span>Date</span>
            <strong><c:out value="${slot.slotDate}"/></strong>
        </div>
        <div class="summary-item">
            <span>Time</span>
            <strong><c:out value="${slot.startTime}"/></strong>
        </div>
    </div>
</div>

<div class="card">
    <h2>Price breakdown</h2>
    <table class="price-table">
        <tr>
            <td>Consultation fee</td>
            <td><fmt:formatNumber value="${quote.consultationFee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
            <td>Loyalty discount</td>
            <td>- <fmt:formatNumber value="${quote.loyaltyDiscount}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
            <td>Insurance covered
                <c:if test="${not empty quote.insurancePlan}">
                    (<c:out value="${quote.insurancePlan}"/>)
                </c:if>
            </td>
            <td>- <fmt:formatNumber value="${quote.insuranceCovered}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr>
            <td>Booking fee</td>
            <td>+ <fmt:formatNumber value="${quote.bookingFee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
        <tr class="total">
            <td>Total to pay</td>
            <td><fmt:formatNumber value="${quote.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td>
        </tr>
    </table>
</div>

<form class="card" action="${pageContext.request.contextPath}/book" method="post">
    <input type="hidden" name="doctor_id" value="${doctor.doctorId}">
    <input type="hidden" name="slot_id" value="${slot.slotId}">
    <div class="field">
        <label for="reason">Reason for the visit <span class="notice">(optional, up to 255 characters)</span></label>
        <textarea id="reason" name="reason" rows="3" maxlength="255"
                  placeholder="For example: chest pain, follow-up, or a routine check-up"></textarea>
    </div>
    <div class="actions form-actions">
        <button class="btn btn-primary" type="submit">Confirm booking</button>
        <a class="btn btn-ghost" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}">Cancel</a>
    </div>
</form>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
