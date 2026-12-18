<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty booking}">
    <c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/>
</c:if>
<c:set var="pageTitle" value="Booking confirmed"/>
<c:set var="activePage" value="appointments"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Confirmed</span>
        <h1>You're all set</h1>
        <p class="lede">Your appointment is booked. Keep the appointment number handy if you need to contact the clinic.</p>
    </div>
</div>

<div class="card">
    <div class="summary-grid">
        <div class="summary-item">
            <span>Appointment</span>
            <strong>#<c:out value="${booking.appointmentId}"/></strong>
        </div>
        <div class="summary-item">
            <span>Doctor</span>
            <strong><c:out value="${booking.doctor.name}"/></strong>
        </div>
        <div class="summary-item">
            <span>Room</span>
            <strong><c:out value="${booking.doctor.room}"/></strong>
        </div>
        <div class="summary-item">
            <span>Date</span>
            <strong><c:out value="${booking.slot.slotDate}"/></strong>
        </div>
        <div class="summary-item">
            <span>Time</span>
            <strong><c:out value="${booking.slot.startTime}"/></strong>
        </div>
        <div class="summary-item">
            <span>Amount to pay</span>
            <strong><fmt:formatNumber value="${booking.invoice.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</strong>
        </div>
        <div class="summary-item">
            <span>Confirmation message</span>
            <strong>
                <c:choose>
                    <c:when test="${booking.notification == 'SENT'}">Sent</c:when>
                    <c:otherwise>Not sent</c:otherwise>
                </c:choose>
            </strong>
        </div>
    </div>
</div>

<c:choose>
    <c:when test="${booking.notification == 'SENT'}">
        <div class="alert alert-success">A confirmation message was sent to your email and phone.</div>
    </c:when>
    <c:otherwise>
        <div class="alert alert-warn">Your booking is confirmed, but the confirmation message could not be sent.</div>
    </c:otherwise>
</c:choose>

<div class="actions">
    <a class="btn btn-primary" href="${pageContext.request.contextPath}/my-appointments">View my appointments</a>
    <a class="btn btn-secondary" href="${pageContext.request.contextPath}/doctors">Book another appointment</a>
</div>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
