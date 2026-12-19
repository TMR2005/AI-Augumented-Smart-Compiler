int stock = 35;
int day = 0;
int lost = 0;
int sold = 0;
int shipped = 0;
int cost = 0;
int revenue = 0;
int orders = 0;
while (day < 12) {
    int demand = 2 * day + 1;
    int price = 30 - day;
    if (stock < demand) {
        lost = lost + demand - stock;
        demand = stock;
    }
    sold = sold + demand;
    revenue = revenue + demand * price;
    stock = stock - demand;
    if (stock < 8) {
        stock = stock + 19;
        shipped = shipped + 19;
        cost = cost + 190;
        orders = orders + 1;
    }
    day = day + 1;
}
print(revenue - cost);
print(lost);
print(stock + sold - shipped);
print(orders);
