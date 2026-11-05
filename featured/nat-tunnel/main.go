package main

import "fmt"

func main() {
	a := 10
	b := 20
	fmt.Println("sum =", add(a, b))
}

func add(x, y int) int {
	return x + y
}
