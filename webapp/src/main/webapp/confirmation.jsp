<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty booking}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title><c:out value="${clinicName}"/> - Booking confirmed</title>
    <style>
        body { font-family: Arial, sans-serif; background:#f4f7fb; margin:0; color:#18324b; }
        header { background:#1d6fb8; color:#fff; padding:16px 32px; }
        main { max-width:620px; margin:24px auto; padding:0 16px; }
        .box { background:#fff; border-radius:10px; padding:20px; margin-bottom:16px;
               box-shadow:0 1px 4px rgba(0,0,0,.12); }
        h2.ok { color:#1e7a3c; margin-top:0; }
        .total { font-size:20px; font-weight:bold; }
        .note { padding:10px; border-radius:6px; background:#e8f6ec; color:#1e5a31; }
        .warn { background:#fff4e0; color:#8a5a00; }
        a { color:#1d6fb8; }
    </style>
</head>
<body>
<header><h2><c:out value="${clinicName}"/></h2></header>
<main>
    <div class="box">
        <h2 class="ok">Your appointment is confirmed</h2>
        <p>Appointment number: <strong>#<c:out value="${booking.appointmentId}"/></strong></p>
        <p>Doctor: <c:out value="${booking.doctor.name}"/><br>
           Room: <c:out value="${booking.doctor.room}"/><br>
           Date: <c:out value="${booking.slot.slotDate}"/><br>
           Time: <c:out value="${booking.slot.startTime}"/></p>
        <p class="total">Amount to pay:
            <fmt:formatNumber value="${booking.invoice.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</p>
        <c:choose>
            <c:when test="${booking.notification == 'SENT'}">
                <p class="note">A confirmation message was sent to you.</p>
            </c:when>
            <c:otherwise>
                <p class="note warn">Your booking is confirmed, but the confirmation message could not be sent.</p>
            </c:otherwise>
        </c:choose>
    </div>
    <p><a href="${pageContext.request.contextPath}/doctors">Back to doctors</a></p>
</main>
</body>
</html>