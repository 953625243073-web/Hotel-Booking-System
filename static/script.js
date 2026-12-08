// Check-out date must be after check-in date

const checkin = document.querySelector(
    'input[name="checkin"]'
);

const checkout = document.querySelector(
    'input[name="checkout"]'
);

if (checkin && checkout) {

    checkin.addEventListener("change", function () {

        checkout.min = checkin.value;

    });

}