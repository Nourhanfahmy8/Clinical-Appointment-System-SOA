<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title><c:out value="${clinicName}"/> - Slots</title>
    <style>
        body { font-family: Arial, sans-serif; background:#f4f7fb; margin:0; }
        header { background:#1d6fb8; color:#fff; padding:16px 32px; }
        main { max-width:900px; margin:24px auto; padding:0 16px; }
        .info { background:#fff; border-radius:10px; padding:16px; margin-bottom:20px;
                box-shadow:0 1px 4px rgba(0,0,0,.12); }
        .day { background:#fff; border-radius:10px; padding:16px; margin-bottom:16px;
               box-shadow:0 1px 4px rgba(0,0,0,.12); }
        .day h3 { margin:0 0 10px; }
        .slot { display:inline-block; margin:4px 8px 4px 0; background:#e8f2fb; color:#1d6fb8;
                padding:8px 14px; border-radius:6px; text-decoration:none; font-weight:bold; }
        .slot:hover { background:#1d6fb8; color:#fff; }
        a.back { color:#1d6fb8; text-decoration:none; }
        .empty { color:#777; }
        input, button { padding:7px 10px; font-size:15px; }
    </style>
</head>
<body>
<header style="display:flex;justify-content:space-between;align-items:center">
    <h2><c:out value="${clinicName}"/> - Available Slots</h2>
    <form action="${pageContext.request.contextPath}/logout" method="post" style="margin:0">
        <button type="submit">Sign out</button>
    </form>
</header>
<main>
    <p><a class="back" href="${pageContext.request.contextPath}/doctors">&larr; Back to doctors</a></p>
    <div class="info">
        <h3><c:out value="${doctor.name}"/> - <c:out value="${doctor.specialty}"/></h3>
        Room: <c:out value="${doctor.room}"/> |
        Fee: <fmt:formatNumber value="${doctor.consultationFee}" minFractionDigits="2"
                               maxFractionDigits="2" groupingUsed="false"/> EGP
    </div>
    <form action="${pageContext.request.contextPath}/slots" method="get" style="margin-bottom:20px">
        <input type="hidden" name="doctor_id" value="${doctor.doctorId}">
        <label for="date">Date:</label>
        <input type="date" id="date" name="date" value="${selectedDate}">
        <button type="submit">Filter</button>
        <a class="back" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}">Show all</a>
    </form>
    <c:if test="${empty slotsByDate}">
        <p class="empty">No available slots.</p>
    </c:if>
    <c:forEach var="entry" items="${slotsByDate}">
        <div class="day">
            <h3><c:out value="${entry.key}"/></h3>
            <c:forEach var="s" items="${entry.value}">
                <a class="slot"
                   href="${pageContext.request.contextPath}/quote?doctor_id=${s.doctorId}&slot_id=${s.slotId}">
                    <c:out value="${s.startTime}"/>
                </a>
            </c:forEach>
        </div>
    </c:forEach>
</main>
</body>
</html>
