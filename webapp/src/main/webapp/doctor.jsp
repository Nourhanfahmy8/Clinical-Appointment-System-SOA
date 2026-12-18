<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/></c:if>
<c:set var="pageTitle" value="Doctor dashboard"/>
<c:set var="activePage" value="dashboard"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Clinic view</span>
        <h1>Doctor dashboard</h1>
        <p class="lede">See one doctor's appointments for a single day and mark a visit as completed.</p>
    </div>
</div>

<c:if test="${param.completed == '1'}">
    <div class="alert alert-success">Visit completed. The patient earned one loyalty visit.</div>
</c:if>

<div class="card">
    <form class="filters" action="${pageContext.request.contextPath}/doctor" method="get">
        <div class="field">
            <label for="doctor_id">Doctor</label>
            <select id="doctor_id" name="doctor_id">
                <c:forEach var="d" items="${doctors}">
                    <option value="${d.doctorId}" ${d.doctorId == selectedDoctorId ? 'selected' : ''}>
                        <c:out value="${d.name}"/> — <c:out value="${d.specialty}"/>
                    </option>
                </c:forEach>
            </select>
        </div>
        <div class="field">
            <label for="date">Date</label>
            <input type="date" id="date" name="date" value="<c:out value='${selectedDate}'/>">
        </div>
        <button class="btn btn-primary" type="submit">Show appointments</button>
    </form>
</div>

<c:choose>
    <c:when test="${empty appointments}">
        <div class="empty-state">
            <h2>No appointments for this day</h2>
            <p>Try another date, or choose a different doctor.</p>
        </div>
    </c:when>
    <c:otherwise>
        <div class="card">
            <div class="section-title">
                <h2><c:out value="${selectedDate}"/></h2>
                <span class="notice">${fn:length(appointments)} appointment(s)</span>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                    <tr>
                        <th>Time</th>
                        <th>Patient</th>
                        <th>Reason</th>
                        <th>Status</th>
                        <th>Action</th>
                    </tr>
                    </thead>
                    <tbody>
                    <c:forEach var="a" items="${appointments}">
                        <tr>
                            <td><strong><c:out value="${a.startTime}"/></strong></td>
                            <td>
                                <strong><c:out value="${a.patientName}"/></strong><br>
                                <span class="notice">Patient #<c:out value="${a.patientId}"/></span>
                            </td>
                            <td><c:out value="${empty a.reason ? '—' : a.reason}"/></td>
                            <td>
                                <c:choose>
                                    <c:when test="${a.status == 'CONFIRMED'}"><span class="badge badge-confirmed">Confirmed</span></c:when>
                                    <c:when test="${a.status == 'CANCELLED'}"><span class="badge badge-cancelled">Cancelled</span></c:when>
                                    <c:when test="${a.status == 'COMPLETED'}"><span class="badge badge-completed">Completed</span></c:when>
                                    <c:otherwise><span class="badge"><c:out value="${a.status}"/></span></c:otherwise>
                                </c:choose>
                            </td>
                            <td>
                                <c:choose>
                                    <c:when test="${a.status == 'CONFIRMED'}">
                                        <form action="${pageContext.request.contextPath}/complete" method="post"
                                              onsubmit="return confirm('Mark this visit as completed? This adds one loyalty visit.');">
                                            <input type="hidden" name="appointment_id" value="${a.appointmentId}">
                                            <input type="hidden" name="doctor_id" value="${selectedDoctorId}">
                                            <input type="hidden" name="date" value="<c:out value='${selectedDate}'/>">
                                            <button class="btn btn-secondary btn-sm" type="submit">Mark completed</button>
                                        </form>
                                    </c:when>
                                    <c:otherwise>
                                        <span class="notice">No action</span>
                                    </c:otherwise>
                                </c:choose>
                            </td>
                        </tr>
                    </c:forEach>
                    </tbody>
                </table>
            </div>
        </div>
    </c:otherwise>
</c:choose>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
