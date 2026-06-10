document.addEventListener('DOMContentLoaded', function () {
  const latInput = document.getElementById('id_latitude');
  const lngInput = document.getElementById('id_longitude');
  if (!latInput || !lngInput) return;

  // create map container
  const mapDiv = document.createElement('div');
  mapDiv.id = 'admin-location-map';
  mapDiv.style = 'height: 300px; margin-top: 10px;';

  // try to insert after longitude input
  const lngField = lngInput.closest('.form-row') || lngInput.parentElement;
  if (lngField && lngField.parentElement) {
    lngField.parentElement.appendChild(mapDiv);
  } else {
    document.body.appendChild(mapDiv);
  }

  const defaultLat = parseFloat(latInput.value) || 0;
  const defaultLng = parseFloat(lngInput.value) || 0;

  const map = L.map('admin-location-map');
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors'
  }).addTo(map);

  let marker = null;
  function setMarker(lat, lng) {
    if (marker) marker.setLatLng([lat, lng]);
    else marker = L.marker([lat, lng], {draggable: true}).addTo(map);
    marker.on('dragend', function (e) {
      const p = e.target.getLatLng();
      latInput.value = p.lat.toFixed(6);
      lngInput.value = p.lng.toFixed(6);
    });
    latInput.value = lat.toFixed(6);
    lngInput.value = lng.toFixed(6);
  }

  if (defaultLat !== 0 || defaultLng !== 0) {
    setMarker(defaultLat, defaultLng);
    map.setView([defaultLat, defaultLng], 13);
  } else if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(function (pos) {
      const lat = pos.coords.latitude;
      const lng = pos.coords.longitude;
      setMarker(lat, lng);
      map.setView([lat, lng], 13);
    }, function () {
      map.setView([0, 0], 2);
    });
  } else {
    map.setView([0, 0], 2);
  }

  map.on('click', function (e) {
    const lat = e.latlng.lat;
    const lng = e.latlng.lng;
    setMarker(lat, lng);
  });
});