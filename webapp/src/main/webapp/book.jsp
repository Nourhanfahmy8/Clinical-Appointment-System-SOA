<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title><c:out value="${clinicName}"/> - Book appointment</title>
    <style>
        body { font-family: Arial, sans-serif; background:#f4f7fb; margin:0; color:#18324b; }
        header { background:#1d6fb8; color:#fff; padding:16px 32px; }
        main { max-width:620px; margin:24px auto; padding:0 16px; }
        .box { background:#fff; border-radius:10px; padding:20px; margin-bottom:16px;
               box-shadow:0 1px 4px rgba(0,0,0,.12); }
        table { width:100%; border-collapse:collapse; }
        td { padding:8px 0; border-bottom:1px solid #e6edf5; }
        td.num { text-align:right; }
        tr.total td { font-weight:bold; font-size:18px; border-bottom:none; padding-top:12px; }
        textarea { width:100%; box-sizing:border-box; padding:8px; font-size:15px; }
        button { background:#1d6fb8; color:#fff; border:none; padding:10px 20px;
                 font-size:16px; border-radius:6px; cursor:pointer; }
        a.back { color:#1d6fb8; text-decoration:none; margin-left:12px; }
    </style>
</head>
<body>
<header><h2><c:out value="${clinicName}"/> - Confirm your booking</h2></header>
<main>
    <div class="box">
        <h3><c:out value="${doctor.name}"/> - <c:out value="${doctor.specialty}"/></h3>
        <p>Room: <c:out value="${doctor.room}"/><br>
           Date: <c:out value="${slot.slotDate}"/><br>
           Time: <c:out value="${slot.startTime}"/></p>
    </div>
    <div class="box">
        <h3>Price</h3>
        <table>
            <tr><td>Consultation fee</td>
                <td class="num"><fmt:formatNumber value="${quote.consultationFee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td></tr>
            <tr><td>Loyalty discount</td>
                <td class="num">- <fmt:formatNumber value="${quote.loyaltyDiscount}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td></tr>
            <tr><td>Insurance covered
                    <c:if test="${not empty quote.insurancePlan}">(<c:out value="${quote.insurancePlan}"/>)</c:if></td>
                <td class="num">- <fmt:formatNumber value="${quote.insuranceCovered}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td></tr>
            <tr><td>Booking fee</td>
                <td class="num">+ <fmt:formatNumber value="${quote.bookingFee}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td></tr>
            <tr class="total"><td>Total to pay</td>
                <td class="num"><fmt:formatNumber value="${quote.total}" minFractionDigits="2" maxFractionDigits="2" groupingUsed="false"/> EGP</td></tr>
        </table>
    </div>
    <form class="box" action="${pageContext.request.contextPath}/book" method="post">
        <input type="hidden" name="doctor_id" value="${doctor.doctorId}">
        <input type="hidden" name="slot_id" value="${slot.slotId}">
        <label for="reason"><strong>Reason for the visit</strong></label><br><br>
        <textarea id="reason" name="reason" rows="3" maxlength="255"></textarea><br><br>
        <button type="submit">Confirm booking</button>
        <a class="back" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}">Cancel</a>
    </form>
</main>
</body>
</html>