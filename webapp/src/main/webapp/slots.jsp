<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/></c:if>
<c:set var="pageTitle" value="Available times"/>
<c:set var="activePage" value="doctors"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Step 2 of 3</span>
        <h1>Available times</h1>
        <p class="lede">
            <strong><c:out value="${doctor.name}"/></strong> · <c:out value="${doctor.specialty}"/> ·
            Room <c:out value="${doctor.room}"/> ·
            <fmt:formatNumber value="${doctor.consultationFee}" minFractionDigits="2"
                              maxFractionDigits="2" groupingUsed="false"/> EGP consultation
        </p>
    </div>
    <div class="actions">
        <a class="btn btn-ghost" href="${pageContext.request.contextPath}/doctors">Back to doctors</a>
        <a class="btn btn-ghost" href="${pageContext.request.contextPath}/my-appointments">My appointments</a>
    </div>
</div>

<c:if test="${not empty rescheduleAppointmentId}">
    <div class="alert alert-info">
        You are choosing a new time for appointment <strong>#<c:out value="${rescheduleAppointmentId}"/></strong>.
        The current time stays booked until you confirm the move.
        <a href="${pageContext.request.contextPath}/my-appointments">Keep the current time</a>
    </div>
</c:if>

<div class="card">
    <form class="filters" action="${pageContext.request.contextPath}/slots" method="get">
        <input type="hidden" name="doctor_id" value="${doctor.doctorId}">
        <c:if test="${not empty rescheduleAppointmentId}">
            <input type="hidden" name="reschedule" value="${rescheduleAppointmentId}">
        </c:if>
        <div class="field">
            <label for="date">Show one date</label>
            <input type="date" id="date" name="date" value="<c:out value='${selectedDate}'/>">
        </div>
        <button class="btn btn-primary" type="submit">Show times</button>
        <a class="btn btn-ghost" href="${pageContext.request.contextPath}/slots?doctor_id=${doctor.doctorId}<c:if test="${not empty rescheduleAppointmentId}">&amp;reschedule=${rescheduleAppointmentId}</c:if>">Show all dates</a>
    </form>
</div>

<c:choose>
    <c:when test="${empty slotsByDate}">
        <div class="empty-state">
            <h2>No open times</h2>
            <p>There are no available slots for this selection. Try another date or choose a different doctor.</p>
            <a class="btn btn-secondary" href="${pageContext.request.contextPath}/doctors">Choose another doctor</a>
        </div>
    </c:when>
    <c:otherwise>
        <c:forEach var="entry" items="${slotsByDate}">
            <section class="card day-card">
                <div class="section-title">
                    <h2><c:out value="${entry.key}"/></h2>
                    <span class="notice">${fn:length(entry.value)} time(s) available</span>
                </div>
                <div class="slot-list">
                    <c:forEach var="s" items="${entry.value}">
                        <c:choose>
                            <c:when test="${not empty rescheduleAppointmentId}">
                                <form class="slot-form" action="${pageContext.request.contextPath}/reschedule" method="post"
                                      onsubmit="return confirm('Move this appointment to this time?');">
                                    <input type="hidden" name="appointment_id" value="${rescheduleAppointmentId}">
                                    <input type="hidden" name="new_slot_id" value="${s.slotId}">
                                    <button class="slot" type="submit"><c:out value="${s.startTime}"/></button>
                                </form>
                            </c:when>
                            <c:otherwise>
                                <a class="slot" href="${pageContext.request.contextPath}/quote?doctor_id=${s.doctorId}&amp;slot_id=${s.slotId}">
                                    <c:out value="${s.startTime}"/>
                                </a>
                            </c:otherwise>
                        </c:choose>
                    </c:forEach>
                </div>
            </section>
        </c:forEach>
    </c:otherwise>
</c:choose>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
