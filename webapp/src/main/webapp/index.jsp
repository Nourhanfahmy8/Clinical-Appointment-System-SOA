<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title><c:out value="${clinicName}"/> - Doctors</title>
    <style>
        body { font-family: Arial, sans-serif; background:#f4f7fb; margin:0; }
        header { background:#1d6fb8; color:#fff; padding:16px 32px; }
        main { max-width:900px; margin:24px auto; padding:0 16px; }
        form { margin-bottom:20px; }
        select, button { padding:8px 12px; font-size:15px; }
        .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:16px; }
        .card { background:#fff; border-radius:10px; padding:16px; box-shadow:0 1px 4px rgba(0,0,0,.12); }
        .card h3 { margin:0 0 6px; }
        .tag { color:#1d6fb8; font-weight:bold; }
        .btn { display:inline-block; margin-top:10px; background:#1d6fb8; color:#fff;
               padding:8px 14px; border-radius:6px; text-decoration:none; }
        .empty { color:#777; }
    </style>
</head>
<body>
<header style="display:flex;justify-content:space-between;align-items:center">
    <h2><c:out value="${clinicName}"/> - Our Doctors</h2>
    <form action="${pageContext.request.contextPath}/logout" method="post" style="margin:0">
        <button type="submit">Sign out</button>
    </form>
</header>
<main>
    <form action="${pageContext.request.contextPath}/doctors" method="get">
        <label for="specialty">Specialty:</label>
        <select name="specialty" id="specialty">
            <option value="">All</option>
            <c:forEach var="sp" items="${specialties}">
                <option value="${sp}" ${sp == selectedSpecialty ? 'selected' : ''}>
                    <c:out value="${sp}"/>
                </option>
            </c:forEach>
        </select>
        <button type="submit">Filter</button>
    </form>
    <c:if test="${empty doctors}">
        <p class="empty">No doctors found.</p>
    </c:if>
    <div class="grid">
        <c:forEach var="d" items="${doctors}">
            <div class="card">
                <h3><c:out value="${d.name}"/></h3>
                <div class="tag"><c:out value="${d.specialty}"/></div>
                <p>Room: <c:out value="${d.room}"/><br>
                   Fee: <fmt:formatNumber value="${d.consultationFee}" minFractionDigits="2"
                                          maxFractionDigits="2" groupingUsed="false"/> EGP</p>
                <a class="btn" href="${pageContext.request.contextPath}/slots?doctor_id=${d.doctorId}">
                    View available slots
                </a>
            </div>
        </c:forEach>
    </div>
</main>
</body>
</html>
