<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en_US"/>
<c:if test="${empty pageReady}"><c:redirect url="${empty sessionScope.patient_id ? '/login' : '/doctors'}"/></c:if>
<c:set var="pageTitle" value="My appointments"/>
<c:set var="activePage" value="appointments"/>
<%@ include file="/WEB-INF/jspf/header.jspf" %>

<div class="page-head">
    <div>
        <span class="eyebrow">Your bookings</span>
        <h1>My appointments</h1>
        <p class="lede">Everything you have booked in one place. You can cancel or move a confirmed appointment.</p>
    </div>
    <a class="btn btn-primary" href="${pageContext.request.contextPath}/doctors">Book new appointment</a>
</div>

<c:if test="${param.cancelled == '1'}">
    <div class="alert alert-success">Appointment cancelled. The time is available again.</div>
</c:if>
<c:if test="${param.rescheduled == '1'}">
    <div class="alert alert-success">Appointment moved to the new time.</div>
    <c:if test="${param.notified == '0'}">
        <div class="alert alert-warn">The new time is confirmed, but the notification message could not be sent.</div>
    </c:if>
</c:if>

<c:choose>
    <c:when test="${empty appointments}">
        <div class="empty-state">
            <h2>No appointments yet</h2>
            <p>When you book a doctor, it will appear here with its date, time, and status.</p>
            <a class="btn btn-primary" href="${pageContext.request.contextPath}/doctors">Find a doctor</a>
        </div>
    </c:when>
    <c:otherwise>
        <div class="card">
            <div class="table-wrap">
                <table>
                    <thead>
                    <tr>
                        <th>Appointment</th>
                        <th>Doctor</th>
                        <th>When</th>
                        <th>Reason</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                    </thead>
                    <tbody>
                    <c:forEach var="a" items="${appointments}">
                        <tr>
                            <td><strong>#<c:out value="${a.appointmentId}"/></strong></td>
                            <td>
                                <strong><c:out value="${a.doctorName}"/></strong><br>
                                <span class="notice"><c:out value="${a.doctorSpecialty}"/> · Room <c:out value="${a.room}"/></span>
                            </td>
                            <td>
                                <strong><c:out value="${a.slotDate}"/></strong><br>
                                <span class="notice"><c:out value="${a.startTime}"/></span>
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
                                        <div class="actions">
                                            <a class="btn btn-secondary btn-sm"
                                               href="${pageContext.request.contextPath}/slots?doctor_id=${a.doctorId}&amp;reschedule=${a.appointmentId}">
                                                Reschedule
                                            </a>
                                            <form action="${pageContext.request.contextPath}/cancel" method="post"
                                                  onsubmit="return confirm('Cancel this appointment? The time will be released.');">
                                                <input type="hidden" name="appointment_id" value="${a.appointmentId}">
                                                <button class="btn btn-danger btn-sm" type="submit">Cancel</button>
                                            </form>
                                        </div>
                                    </c:when>
                                    <c:otherwise>
                                        <span class="notice">No actions</span>
                                    </c:otherwise>
                                </c:choose>
                            </td>
                        </tr>
                    </c:forEach>
                    </tbody>
                </table>
            </div>
        </div>
        <p class="notice">Cancelling a confirmed appointment releases the time for other patients.</p>
    </c:otherwise>
</c:choose>

<%@ include file="/WEB-INF/jspf/footer.jspf" %>
